import {
  SCHEMA_VERSION,
  createDefaultMeta,
  type AppMeta,
  type PrivateNote,
} from "./db";

const BACKUP_APP = "personal-space";

export interface BackupFile {
  app: typeof BACKUP_APP;
  schemaVersion: typeof SCHEMA_VERSION;
  exportedAt: string;
  data: {
    notes: PrivateNote[];
    meta: Record<string, unknown>;
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function validateTimestamp(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0;
}

function validateNote(value: unknown, index: number): asserts value is PrivateNote {
  const position = `第 ${index + 1} 条笔记`;
  if (!isRecord(value)) throw new Error(`${position}不是有效的对象。`);
  if (typeof value.id !== "string" || !value.id.trim()) {
    throw new Error(`${position}缺少有效的 id。`);
  }
  if (typeof value.title !== "string") throw new Error(`${position}缺少 title 文本。`);
  if (typeof value.content !== "string") throw new Error(`${position}缺少 content 文本。`);
  if (!Array.isArray(value.tags) || !value.tags.every((tag) => typeof tag === "string")) {
    throw new Error(`${position}的 tags 必须是字符串数组。`);
  }
  if (!validateTimestamp(value.createdAt)) throw new Error(`${position}缺少有效的 createdAt 时间戳。`);
  if (!validateTimestamp(value.updatedAt)) throw new Error(`${position}缺少有效的 updatedAt 时间戳。`);
}

export function parseBackup(text: string): BackupFile {
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    throw new Error("文件不是合法 JSON，请检查文件内容是否完整。");
  }

  if (!isRecord(value)) throw new Error("备份顶层必须是 JSON 对象。");
  if (value.app !== BACKUP_APP) throw new Error("app 字段不是 personal-space，这不是本站备份。");
  if (value.schemaVersion !== SCHEMA_VERSION) {
    throw new Error(`不支持备份版本 ${String(value.schemaVersion)}，当前仅支持版本 ${SCHEMA_VERSION}。`);
  }
  if (typeof value.exportedAt !== "string") throw new Error("备份缺少 exportedAt 时间。");
  if (!isRecord(value.data)) throw new Error("备份缺少有效的 data 对象。");
  if (!Array.isArray(value.data.notes)) throw new Error("data.notes 必须是数组。");
  if (!isRecord(value.data.meta)) throw new Error("data.meta 必须是对象。");

  const rawNotes: unknown[] = value.data.notes;
  const notes = rawNotes.map((note, index) => {
    validateNote(note, index);
    return note;
  });

  return {
    app: BACKUP_APP,
    schemaVersion: SCHEMA_VERSION,
    exportedAt: value.exportedAt,
    data: {
      notes,
      meta: value.data.meta,
    },
  };
}

export async function readBackupFile(file: File): Promise<BackupFile> {
  if (!file.name.toLocaleLowerCase().endsWith(".json")) {
    throw new Error("文件类型不正确，请选择扩展名为 .json 的备份文件。");
  }

  let text: string;
  try {
    text = await file.text();
  } catch {
    throw new Error("无法读取所选文件，请重新选择。");
  }
  return parseBackup(text);
}

export function metaFromBackup(meta: Record<string, unknown>): AppMeta {
  return {
    ...createDefaultMeta(typeof meta.warningAcknowledged === "boolean" ? meta.warningAcknowledged : false),
    updatedAt: Date.now(),
  };
}

export function downloadBackup(notes: PrivateNote[], meta: AppMeta | undefined): void {
  const backup: BackupFile = {
    app: BACKUP_APP,
    schemaVersion: SCHEMA_VERSION,
    exportedAt: new Date().toISOString(),
    data: {
      notes,
      meta: { ...(meta ?? createDefaultMeta()) },
    },
  };

  const now = new Date();
  const date = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
  const blob = new Blob([JSON.stringify(backup, null, 2)], { type: "application/json;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `personal-space-backup-${date}.json`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
