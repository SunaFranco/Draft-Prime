-- Migración: Colecciones de sobres temáticos asociados a cada Cube de Yu-Gi-Oh

create table if not exists public.cube_packs (
    id uuid primary key default gen_random_uuid(),
    cube_id uuid not null references public.cubes(id) on delete cascade,
    slug text not null,
    name text not null,
    description text not null default '',
    cover_card text not null default '',
    accent_color text not null default '#f59e0b',
    sort_order integer not null default 0,
    created_at timestamptz not null default now(),
    unique (cube_id, slug)
);

create table if not exists public.cube_pack_cards (
    id uuid primary key default gen_random_uuid(),
    pack_id uuid not null references public.cube_packs(id) on delete cascade,
    card_name text not null,
    unique (pack_id, card_name)
);

create index if not exists idx_cube_packs_cube_id on public.cube_packs (cube_id, sort_order);
create index if not exists idx_cube_pack_cards_pack_id on public.cube_pack_cards (pack_id);
