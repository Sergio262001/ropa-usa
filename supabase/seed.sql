-- Semilla idempotente para inicializar una instancia nueva de Supabase después de schema.sql

-- 1. Paquete inicial abierto en la bodega de Anna, TX (75409)
insert into paquetes (ciudad_origen, codigo_postal, estado, casillero)
select 'Anna, TX', '75409', 'abierto', 'Bodega Anna TX'
where not exists (select 1 from paquetes where estado = 'abierto');

-- 2. TRM de arranque (luego se actualiza automáticamente)
insert into trm (fecha, valor)
values (current_date, 3950.00)
on conflict (fecha) do nothing;

-- 3. Catálogo offline base (sincronizado con fixtures/catalogo_co.json)
insert into catalogo (marca, categoria, precio_cop, n) values
  ('Nike', 'tenis', 549900, 3),
  ('Nike', 'camiseta', 139900, 3),
  ('Nike', 'sudadera', 299900, 3),
  ('Nike', 'pantaloneta', 149900, 3),
  ('Nike', 'chaqueta', 419900, 3),
  ('Nike', 'pantalon', 239900, 3),
  ('Jordan', 'tenis', 749900, 3),
  ('Jordan', 'camiseta', 169900, 3),
  ('Jordan', 'sudadera', 369900, 3),
  ('Adidas', 'tenis', 499900, 3),
  ('Adidas', 'camiseta', 129900, 3),
  ('Adidas', 'sudadera', 279900, 3),
  ('Adidas', 'pantaloneta', 139900, 3),
  ('Adidas', 'chaqueta', 369900, 3),
  ('Adidas', 'pantalon', 229900, 3),
  ('Puma', 'tenis', 349900, 3),
  ('Puma', 'camiseta', 99900, 3),
  ('Puma', 'sudadera', 219900, 3),
  ('New Balance', 'tenis', 449900, 3),
  ('Under Armour', 'camiseta', 129900, 3),
  ('Under Armour', 'sudadera', 259900, 3),
  ('Under Armour', 'pantaloneta', 129900, 3),
  ('Calvin Klein', 'jean', 299900, 3),
  ('Calvin Klein', 'camiseta', 149900, 3),
  ('Calvin Klein', 'polo', 199900, 3),
  ('Calvin Klein', 'sudadera', 279900, 3),
  ('Tommy Hilfiger', 'polo', 179900, 3),
  ('Tommy Hilfiger', 'camiseta', 149900, 3),
  ('Tommy Hilfiger', 'jean', 299900, 3),
  ('Tommy Hilfiger', 'chaqueta', 449900, 3),
  ('Ralph Lauren', 'polo', 299900, 3),
  ('Ralph Lauren', 'camiseta', 179900, 3),
  ('Levi''s', 'jean', 249900, 3),
  ('Levi''s', 'camiseta', 99900, 3),
  ('Columbia', 'chaqueta', 459900, 3),
  ('Guess', 'camiseta', 149900, 3),
  ('Guess', 'jean', 279900, 3),
  ('Fear of God Essentials', 'sudadera', 449900, 3),
  ('Fear of God Essentials', 'camiseta', 229900, 3),
  ('Fear of God Essentials', 'pantalon', 389900, 3),
  ('Fear of God Essentials', 'pantaloneta', 249900, 3)
on conflict (marca, categoria) do update set
  precio_cop = excluded.precio_cop,
  n = excluded.n,
  actualizado = now();
