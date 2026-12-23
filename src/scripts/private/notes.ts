import {
  deleteNote,
  getAllNotes,
  putNote,
  type PrivateNote,
} from "./db";

export interface NoteInput {
  title: string;
  content: string;
  tags: string[];
}

function normalizeInput(input: NoteInput): NoteInput {
  return {
    title: input.title.trim(),
    content: input.content,
    tags: [...new Set(input.tags.map((tag) => tag.trim()).filter(Boolean))],
  };
}

export function parseTags(value: string): string[] {
  return value.split(/[,，]/).map((tag) => tag.trim()).filter(Boolean);
}

export function sortNotes(notes: PrivateNote[]): PrivateNote[] {
  return [...notes].sort((a, b) => b.updatedAt - a.updatedAt);
}

export async function listNotes(): Promise<PrivateNote[]> {
  return sortNotes(await getAllNotes());
}

export async function createNote(input: NoteInput): Promise<PrivateNote> {
  const now = Date.now();
  const note: PrivateNote = {
    id: crypto.randomUUID(),
    ...normalizeInput(input),
    createdAt: now,
    updatedAt: now,
  };
  await putNote(note);
  return note;
}

export async function updateNote(note: PrivateNote, input: NoteInput): Promise<PrivateNote> {
  const updated: PrivateNote = {
    ...note,
    ...normalizeInput(input),
    updatedAt: Date.now(),
  };
  await putNote(updated);
  return updated;
}

export async function removeNote(id: string): Promise<void> {
  await deleteNote(id);
}

export function filterNotes(notes: PrivateNote[], query: string): PrivateNote[] {
  const keyword = query.trim().toLocaleLowerCase();
  if (!keyword) return notes;

  return notes.filter((note) => {
    const searchable = [note.title, note.content, ...note.tags].join("\n").toLocaleLowerCase();
    return searchable.includes(keyword);
  });
}
