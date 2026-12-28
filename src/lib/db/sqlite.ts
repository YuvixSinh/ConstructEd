import { DatabaseSync } from "node:sqlite";
import { mkdirSync } from "node:fs";
import type { Assessment, Session } from "@/lib/contracts";

export function createRepository(path: string) {
  const db = new DatabaseSync(path);
  db.exec(
    "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, revision INTEGER NOT NULL, data TEXT NOT NULL); CREATE TABLE IF NOT EXISTS assessments (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, data TEXT NOT NULL);",
  );
  return {
    get(id: string): Session | undefined {
      const row = db.prepare("SELECT data FROM sessions WHERE id = ?").get(id) as
        { data: string } | undefined;
      return row ? (JSON.parse(row.data) as Session) : undefined;
    },
    list(): Session[] {
      return (
        db.prepare("SELECT data FROM sessions ORDER BY rowid DESC").all() as { data: string }[]
      ).map((row) => JSON.parse(row.data) as Session);
    },
    insert(session: Session) {
      db.prepare("INSERT INTO sessions (id,revision,data) VALUES (?,?,?)").run(
        session.id,
        session.revision,
        JSON.stringify(session),
      );
    },
    update(session: Session, expected: number): boolean {
      const result = db
        .prepare("UPDATE sessions SET revision=?,data=? WHERE id=? AND revision=?")
        .run(session.revision, JSON.stringify(session), session.id, expected);
      return result.changes === 1;
    },
    delete(id: string): boolean {
      db.exec("BEGIN");
      try {
        db.prepare("DELETE FROM assessments WHERE session_id=?").run(id);
        const result = db.prepare("DELETE FROM sessions WHERE id=?").run(id);
        db.exec("COMMIT");
        return result.changes === 1;
      } catch (error) {
        db.exec("ROLLBACK");
        throw error;
      }
    },
    saveAssessment(assessment: Assessment) {
      db.prepare("INSERT INTO assessments (id,session_id,data) VALUES (?,?,?)").run(
        assessment.id,
        assessment.sessionId,
        JSON.stringify(assessment),
      );
    },
    getAssessment(id: string): Assessment | undefined {
      const row = db.prepare("SELECT data FROM assessments WHERE id=?").get(id) as
        { data: string } | undefined;
      return row ? (JSON.parse(row.data) as Assessment) : undefined;
    },
    close() {
      db.close();
    },
  };
}
export type Repository = ReturnType<typeof createRepository>;
let repository: Repository | undefined;
export function getRepository(): Repository {
  if (!repository) {
    if (!process.env.TEACHBACK_DB_PATH) mkdirSync(".local", { recursive: true });
    repository = createRepository(process.env.TEACHBACK_DB_PATH ?? ".local/teachback.sqlite");
  }
  return repository;
}
