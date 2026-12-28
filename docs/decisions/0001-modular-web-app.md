# 0001 — Modular web application

## Status

Proposed for the Photosynthesis pilot.

## Context

The pilot needs a responsive workspace, optional speech and a small set of server operations. A single team must be able to run the demo locally and deploy it without coordinating multiple services.

## Decision

Use one Next.js and TypeScript application. Separate UI, session, pedagogy, assessment and persistence modules. Use SQLite for local server persistence and Supabase Postgres for a shared deployment. Keep the storage interface independent of the database.

## Consequences

The initial deployment stays small. Local and shared persistence need matching integration tests. Move work into separate services only when actual scale or ownership needs justify the added operations.
