import {
  createDefaultMeta,
  getMeta,
  openDatabase,
  putMeta,
  replaceAllData,
  type PrivateNote,
} from "./db";
import {
  downloadBackup,
  metaFromBackup,
  readBackupFile,
} from "./backup";
import {
  createNote,
  filterNotes,
  listNotes,
  removeNote,
  updateNote,
} from "./notes";
import {
  describeMeta,
  getPrivateUI,
  openImportPicker,
  readEditor,
  renderNotes,
  setBackupStatus,
  setSaveStatus,
  setSaving,
  showDatabaseWarning,
  showEditor,
} from "./ui";

const VISIT_KEY = "personal-space-visited";
const ui = getPrivateUI();

let notes: PrivateNote[] = [];
let draft: PrivateNote | null = null;
let dirty = false;
let busy = false;

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "发生未知错误。";
}

function hasVisitMarker(): boolean {
  try {
    return localStorage.getItem(VISIT_KEY) !== null;
  } catch {
    return false;
  }
}

function markVisited(): void {
  try {
    localStorage.setItem(VISIT_KEY, new Date().toISOString());
  } catch {
    // 存储被浏览器禁用时仍允许使用笔记，但无法提供跨次清空检测。
    console.warn("无法写入访问标记，数据库清空提示可能不会在下次访问时触发。");
  }
}

function render(): void {
  const visibleNotes = filterNotes(notes, ui.search.value);
  renderNotes(ui, visibleNotes, notes.length, draft?.id || null, ui.search.value);
}

function confirmDiscardChanges(): boolean {
  return !dirty || window.confirm("当前笔记有未保存修改，继续操作将放弃这些修改。是否继续？");
}

function startNewNote(): void {
  if (busy || !confirmDiscardChanges()) return;
  draft = { id: "", title: "", content: "", tags: [], createdAt: 0, updatedAt: 0 };
  dirty = false;
  showEditor(ui, draft);
  render();
  ui.title.focus();
}

function selectNote(id: string): void {
  if (busy || draft?.id === id || !confirmDiscardChanges()) return;
  const note = notes.find((item) => item.id === id);
  if (!note) return;

  draft = { ...note, tags: [...note.tags] };
  dirty = false;
  showEditor(ui, draft);
  render();
}

async function saveCurrentNote(): Promise<void> {
  if (!draft || busy) return;
  const input = readEditor(ui);
  if (!input.title.trim()) {
    setSaveStatus(ui, "保存失败：标题不能为空。", "error");
    ui.title.focus();
    return;
  }

  busy = true;
  setSaving(ui, true);
  setSaveStatus(ui, "保存中…", "saving");
  try {
    const saved = draft.id
      ? await updateNote(draft, input)
      : await createNote(input);
    draft = saved;
    dirty = false;
    notes = await listNotes();
    showEditor(ui, saved);
    render();
    const time = new Date().toLocaleTimeString("zh-CN", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
    setSaveStatus(ui, `已保存 · ${time}`, "saved");
  } catch (error) {
    setSaveStatus(ui, `保存失败：${errorMessage(error)}`, "error");
  } finally {
    busy = false;
    setSaving(ui, false);
  }
}

async function deleteCurrentNote(): Promise<void> {
  if (!draft || busy) return;

  if (!draft.id) {
    if (!window.confirm("确定放弃这篇尚未保存的笔记吗？")) return;
    draft = null;
    dirty = false;
    showEditor(ui, null);
    render();
    return;
  }

  if (!window.confirm(`确定删除笔记“${draft.title}”吗？此操作无法撤销，建议先导出备份。`)) return;

  busy = true;
  setSaving(ui, true);
  setSaveStatus(ui, "正在删除…", "saving");
  try {
    await removeNote(draft.id);
    draft = null;
    dirty = false;
    notes = await listNotes();
    showEditor(ui, null);
    render();
    setSaveStatus(ui, "笔记已删除。", "saved");
  } catch (error) {
    setSaveStatus(ui, `删除失败：${errorMessage(error)}`, "error");
  } finally {
    busy = false;
    setSaving(ui, false);
  }
}

async function exportData(): Promise<void> {
  if (dirty && !window.confirm("当前编辑内容尚未保存，不会包含在备份中。仍要导出吗？")) return;

  setBackupStatus(ui, "正在生成备份文件…", "working");
  try {
    const [latestNotes, meta] = await Promise.all([listNotes(), getMeta()]);
    downloadBackup(latestNotes, meta);
    setBackupStatus(ui, "备份已导出，请将 JSON 文件保存在可靠的位置。", "success");
  } catch (error) {
    setBackupStatus(ui, `导出失败：${errorMessage(error)}`, "error");
  }
}

async function importSelectedFile(): Promise<void> {
  const file = ui.importFile.files?.[0];
  if (!file) return;
  if (busy) {
    setBackupStatus(ui, "请先完成当前保存或删除操作，再导入备份。", "error");
    ui.importFile.value = "";
    return;
  }

  try {
    const backup = await readBackupFile(file);
    const confirmed = window.confirm(
      `备份中包含 ${backup.data.notes.length} 篇笔记。\n\n` +
      "导入将清空并覆盖当前浏览器中的全部笔记和初始化元数据；当前未备份的笔记及未保存修改都会丢失。" +
      "此操作无法撤销，建议先导出当前备份。\n\n确定继续导入吗？",
    );
    if (!confirmed) {
      setBackupStatus(ui, "已取消导入，当前数据未更改。", "idle");
      return;
    }

    busy = true;
    setBackupStatus(ui, "正在校验并写入备份…", "working");
    const restoredMeta = metaFromBackup(backup.data.meta);
    await replaceAllData(backup.data.notes, restoredMeta);
    notes = await listNotes();
    draft = null;
    dirty = false;
    showEditor(ui, null);
    render();
    markVisited();
    const currentMeta = await getMeta();
    setBackupStatus(
      ui,
      `成功导入 ${backup.data.notes.length} 篇笔记。${describeMeta(currentMeta)}`,
      "success",
    );
  } catch (error) {
    setBackupStatus(ui, `导入失败：${errorMessage(error)}当前数据未更改。`, "error");
  } finally {
    busy = false;
    ui.importFile.value = "";
  }
}

async function initialize(): Promise<void> {
  try {
    await openDatabase();
    const visited = hasVisitMarker();
    markVisited();
    const meta = await getMeta();

    if (visited && (!meta || !meta.initialized)) {
      const choice = await showDatabaseWarning(ui);
      if (choice === "ignore") {
        await putMeta(createDefaultMeta(true));
      } else {
        openImportPicker(ui);
      }
    } else if (!meta || !meta.initialized) {
      await putMeta(createDefaultMeta());
    }

    notes = await listNotes();
    render();
    showEditor(ui, null);
    setBackupStatus(ui, describeMeta(await getMeta()), "idle");
  } catch (error) {
    setBackupStatus(ui, `数据库初始化失败：${errorMessage(error)}`, "error");
    showEditor(ui, null);
  }
}

ui.newNote.addEventListener("click", startNewNote);
ui.search.addEventListener("input", render);
ui.form.addEventListener("submit", (event) => {
  event.preventDefault();
  void saveCurrentNote();
});
ui.form.addEventListener("input", () => {
  if (!draft) return;
  dirty = true;
  setSaveStatus(ui, "有未保存修改。", "idle");
});
ui.remove.addEventListener("click", () => void deleteCurrentNote());
ui.exportBackup.addEventListener("click", () => void exportData());
ui.importBackup.addEventListener("click", () => openImportPicker(ui));
ui.importFile.addEventListener("change", () => void importSelectedFile());
ui.notesList.addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) return;
  const button = event.target.closest<HTMLButtonElement>("button[data-note-id]");
  const id = button?.dataset.noteId;
  if (id) selectNote(id);
});

window.addEventListener("beforeunload", (event) => {
  if (!dirty) return;
  event.preventDefault();
  event.returnValue = "";
});

void initialize();
