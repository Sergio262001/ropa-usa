-- Esquema Supabase (PostgreSQL 15). Dos canales separados, una bodega en Anna, TX (75409):
--   1. Saldos en tienda (Ross/Burlington): la compradora escanea → escaneos (todos entran a Bandeja de Aprobación) → revisiones (admins ajustan precio bajo oficial CO) → pedidos
--   2. Caza ofertas tenis (nike.com/adidas.com): el scraper sano avisa en Discord si es 100% rentable → si los admins compran, lo registran en pedidos ('+ Registrar compra online') para controlar el paquete de Anna, TX (US$200)
-- SIN PROBAR todavía contra una instancia real: correr en un proyecto de prueba primero.

create type rol as enum ('mama', 'equipo');
create type origen as enum ('tienda', 'online');
create type estado_aprobacion as enum ('pendiente', 'aprobado', 'rechazado');
create type estado_pedido as enum ('comprado', 'en_casillero', 'enviado', 'en_colombia', 'vendido', 'devuelto');
create type estado_paquete as enum ('abierto', 'enviado', 'recibido');
create type veredicto as enum ('COMPRAR', 'PENSARLO', 'NO COMPRAR', 'PREGUNTAR');

-- Los 3 usuarios: 1 compradora ('mama') + 2 admins ('equipo')
create table perfiles (
  id uuid primary key references auth.users on delete cascade,
  nombre text not null,
  rol rol not null default 'equipo'
);

create or replace function es_del_equipo() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from perfiles where id = auth.uid())
$$;

-- Canal 1: cada escaneo en tienda física (Ross/Burlington) entra a la Bandeja de Aprobación
create table escaneos (
  id uuid primary key,                       -- lo genera el iPhone (funciona sin señal)
  creado_por uuid not null references perfiles default auth.uid(),
  creado_en timestamptz not null,
  tienda text not null,                      -- Ross, Burlington, TJ Maxx, Marshalls
  marca text, categoria text, talla text, upc text,
  precio_usd numeric(8,2) not null check (precio_usd > 0),
  compare_at_usd numeric(8,2),
  veredicto veredicto not null,
  estado_aprobacion estado_aprobacion not null default 'pendiente',
  precio_oficial_co_cop numeric(12,0),
  descuento_vs_oficial numeric(5,4),
  precio_venta_aprobado_cop numeric(12,0),
  embalaje_cop numeric(12,0) not null default 5000,
  comision_vendedor_cop numeric(12,0),
  ganancia_neta_cop numeric(12,0),
  ganancia_cop numeric(12,0),
  margen numeric(6,4),
  foto_etiqueta text, foto_prenda text,      -- rutas en Storage (bucket 'fotos')
  necesita_revision boolean generated always as (estado_aprobacion = 'pendiente') stored
);

create table revisiones (
  escaneo_id uuid primary key references escaneos on delete cascade,
  respuesta veredicto not null check (respuesta in ('COMPRAR', 'NO COMPRAR')),
  precio_oficial_co_cop numeric(12,0),
  descuento_vs_oficial numeric(5,4),
  precio_venta_aprobado_cop numeric(12,0),
  comision_vendedor_cop numeric(12,0),
  ganancia_neta_cop numeric(12,0),
  respondido_por uuid not null references perfiles default auth.uid(),
  respondido_en timestamptz not null default now()
);

-- Paquetes que salen de la bodega en Anna, TX (75409) hacia Colombia (límite de aviso US$200)
create table paquetes (
  id bigint generated always as identity primary key,
  ciudad_origen text not null default 'Anna, TX',
  codigo_postal text not null default '75409',
  estado estado_paquete not null default 'abierto',
  casillero text default 'Bodega Anna TX',
  costo_envio_usd numeric(8,2),              -- lo que cobró de verdad el flete Anna TX → Colombia
  impuestos_cop numeric(12,0),               -- lo que cobró de verdad la aduana
  enviado_en timestamptz, recibido_en timestamptz
);

-- Pedidos consolidados en Anna, TX (aprobados de tienda física + tenis comprados de Discord)
create table pedidos (
  id uuid primary key default gen_random_uuid(),
  origen origen not null,
  escaneo_id uuid references escaneos,        -- Canal 1: escaneo aprobado de tienda
  oferta_url text,                            -- Canal 2: link oficial si se registró compra de Discord
  sku text,
  tienda text not null,                       -- Ross / Burlington / nike.com / adidas.com
  marca text not null, categoria text, talla text,
  precio_usd numeric(8,2) not null check (precio_usd > 0),
  envio_eeuu_usd numeric(8,2) not null default 0,
  precio_oficial_co_cop numeric(12,0),
  precio_venta_objetivo_cop numeric(12,0),
  embalaje_cop numeric(12,0) not null default 5000,
  comision_vendedor_cop numeric(12,0),
  ganancia_estimada_cop numeric(12,0),
  estado estado_pedido not null default 'comprado',
  paquete_id bigint references paquetes,
  precio_venta_cop numeric(12,0),             -- al venderse: para recalibrar márgenes
  creado_por uuid not null references perfiles default auth.uid(),
  creado_en timestamptz not null default now(),
  check ((origen = 'tienda') = (oferta_url is null))
);

create view totales_paquete with (security_invoker = true) as
  select p.id, p.ciudad_origen, p.estado, count(x.id) as prendas,
         coalesce(sum(x.precio_usd), 0) as total_usd,
         coalesce(sum(x.precio_usd), 0) >= 160 as cerca_limite,
         coalesce(sum(x.precio_usd), 0) >= 200 as excede_limite
  from paquetes p left join pedidos x on x.paquete_id = p.id
  group by p.id, p.ciudad_origen, p.estado;

-- Catálogo de precios en Colombia (para decidir sin señal) y TRM diaria
create table catalogo (
  marca text, categoria text, precio_cop numeric(12,0) not null, n int not null default 0,
  actualizado timestamptz not null default now(), primary key (marca, categoria)
);
create table trm (fecha date primary key, valor numeric(10,2) not null);

-- Solo los 3 usuarios leen y escriben
alter table perfiles enable row level security;
alter table escaneos enable row level security;
alter table revisiones enable row level security;
alter table paquetes enable row level security;
alter table pedidos enable row level security;
alter table catalogo enable row level security;
alter table trm enable row level security;

create policy equipo_perfiles on perfiles for select using (es_del_equipo());
create policy equipo_escaneos on escaneos for all using (es_del_equipo()) with check (es_del_equipo());
create policy equipo_revisiones on revisiones for all using (es_del_equipo()) with check (es_del_equipo());
create policy equipo_paquetes on paquetes for all using (es_del_equipo()) with check (es_del_equipo());
create policy equipo_pedidos on pedidos for all using (es_del_equipo()) with check (es_del_equipo());
create policy leer_catalogo on catalogo for select using (es_del_equipo());
create policy leer_trm on trm for select using (es_del_equipo());

create index on escaneos (creado_en desc) where necesita_revision;
create index on pedidos (estado, paquete_id);
