-- Esquema Supabase (PostgreSQL 15). Dos negocios, un mismo casillero:
--   1. Saldos en tienda (Ross/Burlington): la mamá escanea → scans → (amarillo) reviews → orders
--   2. Caza ofertas online (nike.com/adidas.com): el radar avisa en Discord → el equipo compra → orders
-- SIN PROBAR todavía contra una instancia real: correr en un proyecto de prueba primero.

create type rol as enum ('mama', 'equipo');
create type origen as enum ('tienda', 'online');
create type estado_pedido as enum ('comprado', 'en_casillero', 'enviado', 'en_colombia', 'vendido', 'devuelto');
create type estado_paquete as enum ('abierto', 'enviado', 'recibido');
create type veredicto as enum ('COMPRAR', 'PENSARLO', 'NO COMPRAR', 'PREGUNTAR');

-- Los 3 usuarios (se crean al iniciar sesión con Apple)
create table perfiles (
  id uuid primary key references auth.users on delete cascade,
  nombre text not null,
  rol rol not null default 'equipo'
);

create or replace function es_del_equipo() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from perfiles where id = auth.uid())
$$;

-- Negocio 1: cada escaneo en tienda (se sube cuando hay señal)
create table escaneos (
  id uuid primary key,                       -- lo genera el iPhone (funciona sin señal)
  creado_por uuid not null references perfiles default auth.uid(),
  creado_en timestamptz not null,
  tienda text not null,                      -- Ross, Burlington, TJ Maxx, Marshalls
  marca text, categoria text, talla text, upc text,
  precio_usd numeric(8,2) not null check (precio_usd > 0),
  compare_at_usd numeric(8,2),
  veredicto veredicto not null,
  ganancia_cop numeric(12,0), margen numeric(6,4),
  foto_etiqueta text, foto_prenda text,      -- rutas en Storage (bucket 'fotos')
  necesita_revision boolean generated always as (veredicto in ('PENSARLO', 'PREGUNTAR')) stored
);

create table revisiones (
  escaneo_id uuid primary key references escaneos on delete cascade,
  respuesta veredicto not null check (respuesta in ('COMPRAR', 'NO COMPRAR')),
  respondido_por uuid not null references perfiles default auth.uid(),
  respondido_en timestamptz not null default now()
);

-- Paquetes que salen del casillero a Colombia (límite de aviso US$200)
create table paquetes (
  id bigint generated always as identity primary key,
  estado estado_paquete not null default 'abierto',
  casillero text,
  costo_envio_usd numeric(8,2),              -- lo que cobró de verdad el casillero
  impuestos_cop numeric(12,0),               -- lo que cobró de verdad la aduana
  enviado_en timestamptz, recibido_en timestamptz
);

-- Ambos negocios terminan aquí
create table pedidos (
  id uuid primary key default gen_random_uuid(),
  origen origen not null,
  escaneo_id uuid references escaneos,        -- negocio 1
  oferta_url text,                            -- negocio 2
  tienda text not null,                       -- Ross / nike.com / adidas.com …
  marca text not null, categoria text, talla text,
  precio_usd numeric(8,2) not null check (precio_usd > 0),
  envio_eeuu_usd numeric(8,2) not null default 0,
  ganancia_estimada_cop numeric(12,0),
  estado estado_pedido not null default 'comprado',
  paquete_id bigint references paquetes,
  precio_venta_cop numeric(12,0),             -- al venderse: para recalibrar el semáforo
  creado_por uuid not null references perfiles default auth.uid(),
  creado_en timestamptz not null default now(),
  check ((origen = 'tienda') = (oferta_url is null))
);

create view totales_paquete with (security_invoker = true) as
  select p.id, p.estado, count(x.id) as prendas, coalesce(sum(x.precio_usd), 0) as total_usd,
         coalesce(sum(x.precio_usd), 0) >= 160 as cerca_limite, coalesce(sum(x.precio_usd), 0) >= 200 as excede_limite
  from paquetes p left join pedidos x on x.paquete_id = p.id
  group by p.id, p.estado;

-- Catálogo de precios en Colombia (lo descarga el iPhone para decidir sin señal) y TRM diaria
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
