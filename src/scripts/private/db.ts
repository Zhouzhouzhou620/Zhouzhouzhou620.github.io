export const DATABASE_NAME = "personal-space-db";
export const DATABASE_VERSION = 1;
export const SCHEMA_VERSION = 1;
export const NOTE_STORE = "notes";
export const META_STORE = "meta";
export const META_KEY = "app";

export interface PrivateNote {
  id: string;
  title: string;
  content: string;
  tags: string[];
  createdAt: number;
  updatedAt: number;
}

export interface AppMeta {
  key: typeof META_KEY;
  initialized: boolean;
  schemaVersion: number;
  warningAcknowledged: boolean;
  updatedAt: number;
}

let databasePromise: Promise<IDBDatabase> | null = null;

function requestAsPromise<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("IndexedDB 请求失败。"));
  });
}

function transactionAsPromise(transaction: IDBTransaction): Promise<void> {
  return new Promise((resolve, reject) => {
    transaction.oncomplete = () => resolve();
    transaction.onabort = () => reject(transaction.error ?? new Error("IndexedDB 事务已中止。"));
    transaction.onerror = () => {
      // 具体请求错误会由事务的 abort 事件统一返回。
    };
  });
}

export function openDatabase(): Promise<IDBDatabase> {
  if (databasePromise) return databasePromise;

  databasePromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);

    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(NOTE_STORE)) {
        database.createObjectStore(NOTE_STORE, { keyPath: "id" });
      }
      if (!database.objectStoreNames.contains(META_STORE)) {
        database.createObjectStore(META_STORE, { keyPath: "key" });
      }
    };

    request.onsuccess = () => {
      const database = request.result;
      // 未来升级数据库版本时先关闭旧连接，避免阻塞升级事务。
      database.onversionchange = () => database.close();
      resolve(database);
    };
    request.onerror = () => reject(request.error ?? new Error("无法打开 IndexedDB。"));
    request.onblocked = () => reject(new Error("数据库打开被其他页面阻塞，请关闭本站的旧页面后重试。"));
  });

  return databasePromise;
}

export function createDefaultMeta(warningAcknowledged = false): AppMeta {
  return {
    key: META_KEY,
    initialized: true,
    schemaVersion: SCHEMA_VERSION,
    warningAcknowledged,
    updatedAt: Date.now(),
  };
}

export async function getAllNotes(): Promise<PrivateNote[]> {
  const database = await openDatabase();
  const transaction = database.transaction(NOTE_STORE, "readonly");
  return requestAsPromise(transaction.objectStore(NOTE_STORE).getAll()) as Promise<PrivateNote[]>;
}

export async function putNote(note: PrivateNote): Promise<void> {
  const database = await openDatabase();
  const transaction = database.transaction(NOTE_STORE, "readwrite");
  transaction.objectStore(NOTE_STORE).put(note);
  await transactionAsPromise(transaction);
}

export async function deleteNote(id: string): Promise<void> {
  const database = await openDatabase();
  const transaction = database.transaction(NOTE_STORE, "readwrite");
  transaction.objectStore(NOTE_STORE).delete(id);
  await transactionAsPromise(transaction);
}

export async function getMeta(): Promise<AppMeta | undefined> {
  const database = await openDatabase();
  const transaction = database.transaction(META_STORE, "readonly");
  return requestAsPromise(transaction.objectStore(META_STORE).get(META_KEY)) as Promise<AppMeta | undefined>;
}

export async function putMeta(meta: AppMeta): Promise<void> {
  const database = await openDatabase();
  const transaction = database.transaction(META_STORE, "readwrite");
  transaction.objectStore(META_STORE).put(meta);
  await transactionAsPromise(transaction);
}

export async function replaceAllData(notes: PrivateNote[], meta: AppMeta): Promise<void> {
  const database = await openDatabase();
  // 清空和写入放在同一事务中，任一步失败都会回滚，保留导入前数据。
  const transaction = database.transaction([NOTE_STORE, META_STORE], "readwrite");
  const noteStore = transaction.objectStore(NOTE_STORE);
  const metaStore = transaction.objectStore(META_STORE);

  noteStore.clear();
  metaStore.clear();
  notes.forEach((note) => noteStore.put(note));
  metaStore.put(meta);

  await transactionAsPromise(transaction);
}
