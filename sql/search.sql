CREATE TABLE IF NOT EXISTS event_catalog (
    code text PRIMARY KEY,
    description text NOT NULL,
    document tsvector GENERATED ALWAYS AS (to_tsvector('russian', description)) STORED
);
CREATE INDEX IF NOT EXISTS event_catalog_document_idx ON event_catalog USING gin(document);
INSERT INTO event_catalog (code, description) VALUES
('view', 'Просмотр карточек товаров в каталоге'),
('search', 'Поиск товара по названию'),
('cart', 'Добавление товаров в корзину'),
('purchase', 'Покупка товара и расчёт выручки')
ON CONFLICT (code) DO NOTHING;
