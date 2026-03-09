"""
TODO App - タスク管理アプリ

機能:
  - タスクの追加・完了チェック・削除
  - 優先度（高/中/低）と期日の設定
  - ステータスフィルタ（全て/未完了/完了）
  - 完了済みの一括削除
  - JSON ファイルへの永続化
"""

import json
import streamlit as st
from datetime import date, datetime
from pathlib import Path

# ──────────────────────────────────────────────
# 定数
# ──────────────────────────────────────────────
DATA_FILE = Path(__file__).parent / "todos.json"

PRIORITY_ICON  = {"高": "🔴", "中": "🟡", "低": "🟢"}
PRIORITY_ORDER = {"高": 0,    "中": 1,    "低": 2}


# ──────────────────────────────────────────────
# 永続化
# ──────────────────────────────────────────────
def _load() -> list[dict]:
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def _save() -> None:
    DATA_FILE.write_text(
        json.dumps(st.session_state.todos, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ──────────────────────────────────────────────
# セッションステート初期化
# ──────────────────────────────────────────────
if "todos" not in st.session_state:
    st.session_state.todos = _load()

if "filter" not in st.session_state:
    st.session_state.filter = "全て"


# ──────────────────────────────────────────────
# CRUD
# ──────────────────────────────────────────────
def add_todo(title: str, priority: str, due) -> None:
    st.session_state.todos.append({
        "id":         int(datetime.now().timestamp() * 1000),
        "title":      title,
        "done":       False,
        "priority":   priority,
        "due":        due.isoformat() if due else None,
        "created_at": datetime.now().isoformat(),
    })
    _save()


def toggle_todo(todo_id: int) -> None:
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["done"] = not t["done"]
            break
    _save()


def delete_todo(todo_id: int) -> None:
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    _save()


def clear_done() -> None:
    st.session_state.todos = [t for t in st.session_state.todos if not t["done"]]
    _save()


def get_visible() -> list[dict]:
    f     = st.session_state.filter
    todos = st.session_state.todos
    if f == "未完了":
        return [t for t in todos if not t["done"]]
    if f == "完了":
        return [t for t in todos if t["done"]]
    return todos


# ──────────────────────────────────────────────
# ページ設定 & スタイル
# ──────────────────────────────────────────────
st.set_page_config(page_title="TODO", page_icon="✅", layout="centered")

st.markdown("""
<style>
/* タスク行のホバー */
div[data-testid="stHorizontalBlock"]:has(.todo-row):hover {
    background: #f8f8f8;
    border-radius: 8px;
}
/* 完了タスクを薄く */
.done-task { opacity: 0.45; }
/* 優先度バッジ間隔 */
.priority-icon { margin-right: 4px; }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# ヘッダー
# ──────────────────────────────────────────────
st.title("✅ TODO")

# ──────────────────────────────────────────────
# 入力フォーム
# ──────────────────────────────────────────────
with st.form("add_form", clear_on_submit=True):
    c1, c2, c3 = st.columns([5, 1.5, 1.5])
    with c1:
        new_title = st.text_input(
            "タスク名",
            placeholder="新しいタスクを入力...",
            label_visibility="collapsed",
        )
    with c2:
        new_priority = st.selectbox(
            "優先度",
            ["高", "中", "低"],
            index=1,
            label_visibility="collapsed",
        )
    with c3:
        new_due = st.date_input("期日", value=None, label_visibility="collapsed")

    submitted = st.form_submit_button("＋ 追加", type="primary", use_container_width=True)
    if submitted:
        if new_title.strip():
            add_todo(new_title.strip(), new_priority, new_due)
            st.rerun()
        else:
            st.warning("タスク名を入力してください")


# ──────────────────────────────────────────────
# フィルタ & 統計バー
# ──────────────────────────────────────────────
st.divider()

all_todos = st.session_state.todos
total_n   = len(all_todos)
done_n    = sum(1 for t in all_todos if t["done"])
pending_n = total_n - done_n

fc1, fc2, fc3, fc4 = st.columns([1, 1, 1, 2])
for col, label, count in zip(
    [fc1, fc2, fc3],
    ["全て", "未完了", "完了"],
    [total_n, pending_n, done_n],
):
    with col:
        is_active = st.session_state.filter == label
        if st.button(
            f"{label}  {count}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
            key=f"btn_filter_{label}",
        ):
            st.session_state.filter = label
            st.rerun()

with fc4:
    if done_n > 0:
        if st.button("🗑️ 完了済みを一括削除", use_container_width=True):
            clear_done()
            st.rerun()


# ──────────────────────────────────────────────
# タスク一覧
# ──────────────────────────────────────────────
st.divider()

items = sorted(
    get_visible(),
    key=lambda t: (t["done"], PRIORITY_ORDER.get(t["priority"], 1), t.get("created_at", "")),
)

if not items:
    st.info("タスクがありません ✨")
else:
    today = date.today()
    for todo in items:
        c_chk, c_main, c_del = st.columns([0.5, 9, 0.5])

        # チェックボックス
        with c_chk:
            checked = st.checkbox(
                "",
                value=todo["done"],
                key=f"chk_{todo['id']}",
            )
            if checked != todo["done"]:
                toggle_todo(todo["id"])
                st.rerun()

        # タスク本文
        with c_main:
            icon  = PRIORITY_ICON.get(todo["priority"], "")
            title = todo["title"]
            name  = f"~~{title}~~" if todo["done"] else title

            due_badge = ""
            if todo.get("due"):
                d = date.fromisoformat(todo["due"])
                if not todo["done"] and d < today:
                    due_badge = f"　:red[⏰ 期限切れ {todo['due']}]"
                else:
                    due_badge = f"　:gray[📅 {todo['due']}]"

            st.markdown(f"{icon} {name}{due_badge}")

        # 削除ボタン
        with c_del:
            if st.button("✕", key=f"del_{todo['id']}", help="削除"):
                delete_todo(todo["id"])
                st.rerun()


# ──────────────────────────────────────────────
# フッター
# ──────────────────────────────────────────────
if total_n > 0:
    st.divider()
    pct = int(done_n / total_n * 100) if total_n else 0
    st.caption(f"進捗: {done_n} / {total_n} 件完了 ({pct}%)")
    st.progress(pct / 100)
