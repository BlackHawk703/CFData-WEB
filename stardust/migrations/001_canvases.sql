create table if not exists canvases (
  id uuid primary key,
  owner_sub text not null,
  stage text not null default 'production',
  title text not null default '未命名画布',
  content jsonb not null default '{"version":1,"strokes":[],"background":"#0b0d15"}'::jsonb,
  thumbnail text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists canvases_owner_stage_updated_idx
  on canvases (owner_sub, stage, updated_at desc);
