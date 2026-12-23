import type { AppMeta, PrivateNote } from "./db";
import { parseTags, type NoteInput } from "./notes";

function byId<T extends HTMLElement>(id: string): T {
  const element = document.getElementById(id);
  if (!element) throw new Error(`页面缺少必要元素：${id}`);
  return element as T;
}

export function getPrivateUI() {
  return {
    newNote: byId<HTMLButtonElement>("new-note"),
    search: byId<HTMLInputElement>("note-search"),
    notesList: byId<HTMLUListElement>("notes-list"),
    notesCount: byId<HTMLParagraphElement>("notes-count"),
    notesEmpty: byId<HTMLElement>("notes-empty"),
    searchEmpty: byId<HTMLElement>("search-empty"),
    editorEmpty: byId<HTMLElement>("editor-empty"),
    form: byId<HTMLFormElement>("note-form"),
    title: byId<HTMLInputElement>("note-title"),
    content: byId<HTMLTextAreaElement>("note-content"),
    tags: byId<HTMLInputElement>("note-tags"),
    save: byId<HTMLButtonElement>("save-note"),
    remove: byId<HTMLButtonElement>("delete-note"),
    saveStatus: byId<HTMLParagraphElement>("save-status"),
    exportBackup: byId<HTMLButtonElement>("export-backup"),
    importBackup: byId<HTMLButtonElement>("import-backup"),
    importFile: byId<HTMLInputElement>("import-file"),
    backupStatus: byId<HTMLParagraphElement>("backup-status"),
    warningDialog: byId<HTMLDialogElement>("database-warning"),
    warningImport: byId<HTMLButtonElement>("warning-import"),
    warningIgnore: byId<HTMLButtonElement>("warning-ignore"),
  };
}

export type PrivateUI = ReturnType<typeof getPrivateUI>;

const timeFormatter = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

export function renderNotes(
  ui: PrivateUI,
  visibleNotes: PrivateNote[],
  total: number,
  selectedId: string | null,
  query: string,
): void {
  const items = visibleNotes.map((note) => {
    const item = document.createElement("li");
    const button = document.createElement("button");
    const title = document.createElement("span");
    const time = document.createElement("time");
    const tags = document.createElement("span");

    button.type = "button";
    button.className = "note-list-button";
    button.dataset.noteId = note.id;
    button.setAttribute("aria-current", String(note.id === selectedId));

    title.className = "note-list-title";
    title.textContent = note.title;
    time.className = "note-list-meta";
    time.dateTime = new Date(note.updatedAt).toISOString();
    time.textContent = `更新于 ${timeFormatter.format(note.updatedAt)}`;
    tags.className = "note-list-tags";
    tags.textContent = note.tags.length > 0 ? note.tags.map((tag) => `#${tag}`).join(" ") : "无标签";

    button.append(title, time, tags);
    item.append(button);
    return item;
  });

  // 所有用户文本均通过 textContent 写入，不作为 HTML 解析。
  ui.notesList.replaceChildren(...items);
  ui.notesList.hidden = visibleNotes.length === 0;
  ui.notesEmpty.hidden = total !== 0;
  ui.searchEmpty.hidden = !(total > 0 && visibleNotes.length === 0);
  ui.notesCount.textContent = query.trim()
    ? `找到 ${visibleNotes.length} 篇，共 ${total} 篇`
    : `共 ${total} 篇，按更新时间排序`;
}

export function showEditor(ui: PrivateUI, note: PrivateNote | null): void {
  ui.form.hidden = note === null;
  ui.editorEmpty.hidden = note !== null;
  if (!note) return;

  ui.title.value = note.title;
  ui.content.value = note.content;
  ui.tags.value = note.tags.join("，");
  ui.save.textContent = note.id ? "保存修改" : "保存笔记";
  ui.remove.textContent = note.id ? "删除笔记" : "取消新建";
  setSaveStatus(ui, note.id ? "修改后请点击“保存修改”。" : "填写内容后请点击“保存笔记”。", "idle");
}

export function readEditor(ui: PrivateUI): NoteInput {
  return {
    title: ui.title.value,
    content: ui.content.value,
    tags: parseTags(ui.tags.value),
  };
}

export function setSaveStatus(ui: PrivateUI, message: string, state: "idle" | "saving" | "saved" | "error"): void {
  ui.saveStatus.textContent = message;
  ui.saveStatus.dataset.state = state;
}

export function setBackupStatus(ui: PrivateUI, message: string, state: "idle" | "working" | "success" | "error"): void {
  ui.backupStatus.textContent = message;
  ui.backupStatus.dataset.state = state;
}

export function setSaving(ui: PrivateUI, saving: boolean): void {
  ui.save.disabled = saving;
  ui.remove.disabled = saving;
}

export function openImportPicker(ui: PrivateUI): void {
  ui.importFile.value = "";
  ui.importFile.click();
}

export function showDatabaseWarning(ui: PrivateUI): Promise<"import" | "ignore"> {
  return new Promise((resolve) => {
    const cleanup = () => {
      ui.warningImport.removeEventListener("click", chooseImport);
      ui.warningIgnore.removeEventListener("click", chooseIgnore);
      ui.warningDialog.removeEventListener("cancel", preventCancel);
    };
    const choose = (choice: "import" | "ignore") => {
      cleanup();
      ui.warningDialog.close();
      resolve(choice);
    };
    const chooseImport = () => choose("import");
    const chooseIgnore = () => choose("ignore");
    const preventCancel = (event: Event) => event.preventDefault();

    ui.warningImport.addEventListener("click", chooseImport);
    ui.warningIgnore.addEventListener("click", chooseIgnore);
    ui.warningDialog.addEventListener("cancel", preventCancel);
    ui.warningDialog.showModal();
  });
}

export function describeMeta(meta: AppMeta | undefined): string {
  return meta?.initialized ? "本地数据库已初始化。" : "本地数据库尚未写入初始化信息。";
}
