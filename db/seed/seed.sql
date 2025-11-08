-- ===========================
-- SEED DATA: CATEGORIES
-- ===========================
INSERT INTO categories (name, slug)
VALUES
  ('Tortas', 'tortas'),
  ('Postres', 'postres'),
  ('Panes', 'panes'),
  ('Galletas', 'galletas'),
  ('Pasteles Individuales', 'pasteles-individuales'),
  ('Bebidas', 'bebidas'),
  ('Salados', 'salados'),
  ('Especiales de Temporada', 'especiales-de-temporada'),
  ('Decoraciones', 'decoraciones'),
  ('Ingredientes', 'ingredientes')
ON CONFLICT (slug) DO NOTHING;

-- ===========================
-- SEED DATA: TAGS
-- ===========================
INSERT INTO tags (name, slug)
VALUES
  -- Tipos de sabores
  ('Chocolate', 'chocolate'),
  ('Vainilla', 'vainilla'),
  ('Fresa', 'fresa'),
  ('Lúcuma', 'lucuma'),
  ('Maracuyá', 'maracuya'),
  ('Mango', 'mango'),
  ('Coco', 'coco'),

  -- Tipos de productos
  ('Sin Azúcar', 'sin-azucar'),
  ('Sin Gluten', 'sin-gluten'),
  ('Vegano', 'vegano'),
  ('Integral', 'integral'),

  -- Eventos o temporadas
  ('Cumpleaños', 'cumpleanos'),
  ('Bodas', 'bodas'),
  ('Navidad', 'navidad'),
  ('San Valentín', 'san-valentin'),
  ('Fiestas Patrias', 'fiestas-patrias'),

  -- Otros
  ('Decorado con Fondant', 'decorado-con-fondant'),
  ('Relleno de Crema', 'relleno-de-crema'),
  ('Frutos Secos', 'frutos-secos'),
  ('Clásico', 'clasico')
ON CONFLICT (slug) DO NOTHING;
