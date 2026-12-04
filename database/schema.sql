-- El cargador selecciona el esquema de destino dentro de la misma transacción.
CREATE TABLE IF NOT EXISTS lotes_originacion (
    lote_id text PRIMARY KEY CHECK (btrim(lote_id) <> ''),
    fuente_sha256 text NOT NULL CHECK (fuente_sha256 ~ '^[a-f0-9]{64}$'),
    registrado_en timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS originaciones (
    id_prestamo text PRIMARY KEY CHECK (btrim(id_prestamo) <> ''),
    lote_id text NOT NULL REFERENCES lotes_originacion (lote_id),
    fecha_origen date NOT NULL,
    importe_usd numeric(14, 2) NOT NULL CHECK (importe_usd > 0 AND importe_usd <> 'NaN'::numeric)
);
