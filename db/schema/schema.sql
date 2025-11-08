-- ================================================================================
-- CREACIÓN DE BASE DE DATOS
-- ================================================================================
-- CREATE DATABASE elymar_bakery ENCODING 'UTF8';

-- ================================================================================
-- 0) FUNCIONES COMUNES
-- ================================================================================
-- Mantener updated_at automáticamente
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Tipos y utilidades
CREATE TYPE user_role AS ENUM ('customer','driver','admin');
CREATE TYPE order_status AS ENUM ('CREATED','CONFIRMED','PREPARING','DISPATCHED','ON_ROUTE','DELIVERED', 'COMPLETED', 'CANCELLED');
CREATE TYPE movement_type AS ENUM ('IN','OUT','RESERVE','RELEASE','ADJUST');

-- Herramienta para indexar
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ================================================================================
-- 1) AUTH MODULE: módulo de autenticación y usuarios
-- ================================================================================

-- ================
-- 1.1) USUARIOS
-- ================
CREATE TABLE users (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email         VARCHAR(200) NOT NULL UNIQUE,
  full_name     VARCHAR(255) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          user_role NOT NULL DEFAULT 'customer',
  fcm_token     TEXT,
  is_active     BOOLEAN DEFAULT true,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX ix_users_role ON users(role);

CREATE TRIGGER trg_users_updated
BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =========================
-- 1.2) REFRESH TOKENS
-- ========================
CREATE TABLE refresh_tokens (
  token         TEXT PRIMARY KEY,
  user_id       BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at    TIMESTAMPTZ DEFAULT NOW(),
  expires_at    TIMESTAMPTZ NOT NULL,
  revoked       BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX ix_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX ix_refresh_tokens_expires ON refresh_tokens(expires_at);

-- ==================================
-- 1.3) DIRECCIONES POR USUARIO
-- ==================================
CREATE TABLE addresses (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id       BIGINT REFERENCES users(id) ON DELETE CASCADE,
  tag           TEXT,
  line1         TEXT NOT NULL,
  line2         TEXT,
  city          TEXT NOT NULL,
  state         TEXT,
  postal_code   TEXT,
  country       TEXT NOT NULL DEFAULT 'PE',
  lat           DOUBLE PRECISION,
  lng           DOUBLE PRECISION,
  is_default    BOOLEAN DEFAULT false,
  is_active     BOOLEAN DEFAULT true,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX ix_addresses_user ON addresses(user_id);
CREATE INDEX ix_addresses_geo ON addresses(lat,lng);

CREATE TRIGGER trg_addresses_updated
BEFORE UPDATE ON addresses
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ================================================================================
-- 2) CATALOG MODULE: módulo de catálogo: categorías, tags, productos
-- ================================================================================

-- ==================
-- 2.1) CATEGORÍAS
-- ==================
CREATE TABLE categories (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          TEXT NOT NULL UNIQUE,
  slug          TEXT NOT NULL UNIQUE,
  is_active     BOOLEAN DEFAULT true,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TRIGGER trg_categories_updated
BEFORE UPDATE ON categories
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =================
-- 2.2) ETIQUETAS
-- =================
CREATE TABLE tags (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name          TEXT NOT NULL,
  slug          TEXT NOT NULL UNIQUE,
  is_active     BOOLEAN DEFAULT true,
  created_at    TIMESTAMPTZ DEFAULT now(),
  updated_at    TIMESTAMPTZ DEFAULT now()
);

CREATE TRIGGER trg_tags_updated
BEFORE UPDATE ON tags
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ================
-- 2.3) PRODUCTOS
-- ================
CREATE TABLE products (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  category_id  BIGINT NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
  name         TEXT NOT NULL,
  slug         TEXT NOT NUll,
  description  TEXT,
  price        NUMERIC(10,2) NOT NULL CHECK (price > 0),
  is_active    BOOLEAN DEFAULT true,
  created_at   TIMESTAMPTZ DEFAULT NOW(),
  updated_at   TIMESTAMPTZ DEFAULT now(),
  UNIQUE (category_id, slug)
);
CREATE INDEX ix_products_category ON products(category_id);
-- Index para optimizar búsquedas por nombre
CREATE INDEX ix_products_name_trgm ON products USING GIN (name gin_trgm_ops);

CREATE TRIGGER trg_products_updated
BEFORE UPDATE ON products
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ===================================
-- 2.4) RELACIÓN PRODUCTOS ETIQUETAS
-- ===================================
CREATE TABLE product_tags (
  product_id BIGINT NOT NULL REFERENCES products(id)   ON DELETE CASCADE,
  tag_id     BIGINT NOT NULL REFERENCES tags(id)       ON DELETE CASCADE,
  PRIMARY KEY (product_id, tag_id)
);
CREATE INDEX ix_product_tags_tag ON product_tags(tag_id);

-- ================================================================================
-- 3) ORDERS MODULE: módulo para el manejo de órdenes y deliveries
-- ================================================================================

-- ================
-- 3.1) ÓRDENES
-- ================
CREATE TABLE orders (
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id        BIGINT NOT NULL REFERENCES users(id),
  code           TEXT,
  status         order_status NOT NULL DEFAULT 'CREATED',
  eta_seconds    INTEGER,
  total_amount   NUMERIC(10,2) NOT NULL DEFAULT 0,
  is_active      BOOLEAN DEFAULT true,
  created_at     TIMESTAMPTZ DEFAULT NOW(),
  updated_at     TIMESTAMPTZ DEFAULT NOW(),
  delivered_at   TIMESTAMPTZ
);
CREATE INDEX ix_orders_user ON orders(user_id);
CREATE INDEX ix_orders_status ON orders(status);
CREATE INDEX ix_orders_created ON orders(created_at);

CREATE TRIGGER trg_order_updated
BEFORE UPDATE ON orders
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ===============================================================================================
-- 2.2) DIRECCIÓN DE PEDIDO: Snapshot por si el usuario cambia su dirección no afectar al pedido
-- ===============================================================================================

CREATE TABLE order_addresses (
  id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id          BIGINT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  order_address_id  BIGINT NOT NULL,
  recipient_name    TEXT,
  phone             TEXT,
  line1             TEXT NOT NULL,
  line2             TEXT,
  city              TEXT NOT NULL,
  state             TEXT,
  postal_code       TEXT,
  country           TEXT NOT NULL DEFAULT 'PE',
  lat               DOUBLE PRECISION,
  lng               DOUBLE PRECISION,
  is_active         BOOLEAN DEFAULT true,
  created_at        TIMESTAMPTZ DEFAULT NOW(),
  updated_at        TIMESTAMPTZ DEFAULT NOW()
);
CREATE UNIQUE INDEX ux_order_addresses_order ON order_addresses(order_id);

CREATE TRIGGER trg_order_addresses_updated
BEFORE UPDATE ON order_addresses
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================
-- 2.3) PRODUCTOS DE UNA ORDEN
-- =============================
CREATE TABLE order_items (
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id       BIGINT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  product_id     BIGINT NOT NULL REFERENCES products(id),
  product_name   TEXT NOT NULL,
  unit_price     NUMERIC(10,2) NOT NULL,
  quantity       INTEGER NOT NULL CHECK (quantity > 0),
  subtotal       NUMERIC(10,2) NOT NULL,
  is_active      BOOLEAN DEFAULT true,
  created_at     TIMESTAMPTZ DEFAULT NOW(),
  updated_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_order_items_order ON order_items(order_id);

CREATE TRIGGER trg_order_items_updated
BEFORE UPDATE ON order_items
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =================================================
-- 3.3) ENVÍO: Relación del pedido con repartidor
-- =================================================
CREATE TABLE deliveries (
  id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_id         BIGINT NOT NULL UNIQUE REFERENCES orders(id) ON DELETE CASCADE,
  driver_user_id   BIGINT REFERENCES users(id),
  assigned_at      TIMESTAMPTZ,
  started_at       TIMESTAMPTZ,
  completed_at     TIMESTAMPTZ,
  last_lat         DOUBLE PRECISION,
  last_lng         DOUBLE PRECISION,
  last_ts          TIMESTAMPTZ,
  is_active        BOOLEAN DEFAULT true,
  created_at       TIMESTAMPTZ DEFAULT NOW(),
  updated_at       TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_deliveries_driver ON deliveries(driver_user_id);
CREATE INDEX ix_deliveries_last_ts ON deliveries(last_ts);

CREATE TRIGGER trg_deliveries_updated
BEFORE UPDATE ON deliveries
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ================================================================================
-- 4) INVENTORY MODULE: módulo para manejo de inventario y auditoría
-- ================================================================================
-- ===========================
-- 4.1) STOCK POR PRODUCTO
-- ===========================
CREATE TABLE product_stock (
  product_id     BIGINT PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
  qty_on_hand    INTEGER NOT NULL DEFAULT 0,
  qty_reserved   INTEGER NOT NULL DEFAULT 0,
  reorder_level  INTEGER NOT NULL DEFAULT 0,
  updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_product_stock_updated
BEFORE UPDATE ON product_stock
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =========================================================================================
-- 4.2) MOVIMIENTOS DE INVENTARIO: Solo hay registros en la tabla (NO EDITAR, NO ELIMINAR)
--      sirve como auditoría
-- ==========================================================================================
CREATE TABLE inventory_movements (
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  product_id     BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  order_id       BIGINT REFERENCES orders(id) ON DELETE SET NULL,
  order_item_id  BIGINT REFERENCES order_items(id) ON DELETE SET NULL,
  type           movement_type NOT NULL,
  quantity       INTEGER NOT NULL CHECK (quantity > 0),
  reason         TEXT,
  created_at     TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_movements_product ON inventory_movements(product_id);
CREATE INDEX ix_movements_order ON inventory_movements(order_id);
CREATE INDEX ix_movements_created ON inventory_movements(created_at);
