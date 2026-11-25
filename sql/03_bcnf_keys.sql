DO $$
DECLARE
    events_table regclass := 'public.benchmark_events'::regclass;
    event_id_att smallint;
    created_at_att smallint;
    primary_key_columns smallint[];
BEGIN
    SELECT attnum
    INTO event_id_att
    FROM pg_attribute
    WHERE attrelid = events_table
      AND attname = 'event_id'
      AND NOT attisdropped;

    SELECT attnum
    INTO created_at_att
    FROM pg_attribute
    WHERE attrelid = events_table
      AND attname = 'created_at'
      AND NOT attisdropped;

    SELECT conkey
    INTO primary_key_columns
    FROM pg_constraint
    WHERE conrelid = events_table
      AND contype = 'p';

    IF primary_key_columns IS NULL THEN
        ALTER TABLE public.benchmark_events
            ADD CONSTRAINT benchmark_events_pkey
            PRIMARY KEY (event_id, created_at);
    ELSIF primary_key_columns IS DISTINCT FROM ARRAY[event_id_att, created_at_att] THEN
        RAISE EXCEPTION
            'benchmark_events has a primary key that does not match (event_id, created_at)';
    END IF;
END;
$$;
