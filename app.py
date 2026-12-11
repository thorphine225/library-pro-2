import sqlite3
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)
DB_PATH = "library.db"

HTML_PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Library Pro 2</title>
  <style>
    * { box-sizing: border-box; font-family: Tahoma, Arial, sans-serif; }
    body {
      margin: 0;
      background: #0f172a;
      color: #f8fafc;
      padding: 24px;
    }
    .container {
      max-width: 900px;
      margin: 0 auto;
    }
    h1 {
      margin: 0 0 8px;
      font-size: 28px;
      color: #38bdf8;
    }
    .subtitle {
      color: #94a3b8;
      margin-bottom: 24px;
    }
    .card {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 18px;
      margin-bottom: 18px;
    }
    .row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    input {
      flex: 1;
      min-width: 180px;
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid #475569;
      background: #0f172a;
      color: #f8fafc;
      font-size: 14px;
    }
    button {
      padding: 10px 16px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      font-weight: bold;
      font-size: 14px;
    }
    .btn-add { background: #22c55e; color: #052e16; }
    .btn-read { background: #a855f7; color: #fff; }
    .btn-borrow { background: #38bdf8; color: #082f49; }
    .btn-return { background: #facc15; color: #422006; }
    .btn-del { background: #ef4444; color: #fff; }
    table {
      width: 100%;
      border-collapse: collapse;
    }
    th, td {
      padding: 12px;
      text-align: right;
      border-bottom: 1px solid #334155;
    }
    th { color: #94a3b8; font-size: 13px; }
    .badge-ok {
      background: rgba(34, 197, 94, 0.15);
      color: #4ade80;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
    }
    .badge-out {
      background: rgba(248, 113, 113, 0.15);
      color: #f87171;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
    }
    .actions { display: flex; gap: 8px; flex-wrap: wrap; }
  </style>
</head>
<body>
  <div class="container">
    <h1>Library Pro 2</h1>
    <div class="subtitle">إدارة الكتب والقراءة والاستعارة بقاعدة بيانات SQLite</div>

    <div class="card">
      <form id="addForm" class="row">
        <input id="titleInput" type="text" placeholder="اسم الكتاب (مطلوب)" required />
        <input id="authorInput" type="text" placeholder="اسم المؤلف (اختياري)" />
        <input id="urlInput" type="url" placeholder="رابط PDF أو قراءة (اختياري)" />
        <button class="btn-add" type="submit">إضافة كتاب</button>
      </form>
    </div>

    <div class="card">
      <div class="row" style="margin-bottom: 14px;">
        <input id="searchInput" type="text" placeholder="ابحث باسم الكتاب أو المؤلف..." />
      </div>
      <table>
        <thead>
          <tr>
            <th>الكتاب</th>
            <th>المؤلف</th>
            <th>الحالة</th>
            <th>الإجراءات</th>
          </tr>
        </thead>
        <tbody id="booksBody"></tbody>
      </table>
    </div>
  </div>

  <script>
    const booksBody = document.getElementById("booksBody");
    const addForm = document.getElementById("addForm");
    const titleInput = document.getElementById("titleInput");
    const authorInput = document.getElementById("authorInput");
    const urlInput = document.getElementById("urlInput");
    const searchInput = document.getElementById("searchInput");

    let allBooks = [];

    async function loadBooks() {
      const res = await fetch("/api/books");
      const data = await res.json();
      allBooks = data.books || [];
      renderBooks();
    }

    function renderBooks() {
      const q = searchInput.value.trim().toLowerCase();
      const filtered = allBooks.filter(b =>
        b.title.toLowerCase().includes(q) || b.author.toLowerCase().includes(q)
      );

      if (filtered.length === 0) {
        booksBody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:#94a3b8;">لا توجد كتب مطابقة</td></tr>';
        return;
      }

      booksBody.innerHTML = filtered.map(b => `
        <tr>
          <td><strong>${escapeHtml(b.title)}</strong></td>
          <td>${escapeHtml(b.author)}</td>
          <td>${b.borrowed ? '<span class="badge-out">مستعار</span>' : '<span class="badge-ok">متاح</span>'}</td>
          <td>
            <div class="actions">
              <button class="btn-read" onclick="readBook('${escapeAttr(b.read_url || '')}')">قراءة</button>
              <button class="${b.borrowed ? 'btn-return' : 'btn-borrow'}" onclick="toggleBorrow(${b.id})">
                ${b.borrowed ? 'إرجاع' : 'استعارة'}
              </button>
              <button class="btn-del" onclick="deleteBook(${b.id})">حذف</button>
            </div>
          </td>
        </tr>
      `).join("");
    }

    function readBook(url) {
      if (!url) {
        alert("لم يتم إضافة رابط قراءة لهذا الكتاب بعد");
        return;
      }
      window.open(url, "_blank", "noopener,noreferrer");
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function escapeAttr(str) {
      return escapeHtml(str).replace(/'/g, "&#39;");
    }

    addForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const title = titleInput.value.trim();
      const author = authorInput.value.trim();
      const read_url = urlInput.value.trim();
      if (!title) return;

      const res = await fetch("/api/books", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, author, read_url })
      });
      if (res.ok) {
        titleInput.value = "";
        authorInput.value = "";
        urlInput.value = "";
        await loadBooks();
      }
    });

    async function toggleBorrow(id) {
      await fetch(`/api/books/${id}/borrow`, { method: "PATCH" });
      await loadBooks();
    }

    async function deleteBook(id) {
      await fetch(`/api/books/${id}`, { method: "DELETE" });
      await loadBooks();
    }

    searchInput.addEventListener("input", renderBooks);
    loadBooks();
  </script>
</body>
</html>
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL DEFAULT 'غير محدد',
            borrowed INTEGER NOT NULL DEFAULT 0,
            read_url TEXT NOT NULL DEFAULT ''
        )
        """
    )
    cols = [r[1] for r in conn.execute("PRAGMA table_info(books)").fetchall()]
    if "read_url" not in cols:
        conn.execute("ALTER TABLE books ADD COLUMN read_url TEXT NOT NULL DEFAULT ''")

    count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    if count == 0:
        conn.executemany(
            "INSERT INTO books (title, author, borrowed, read_url) VALUES (?, ?, ?, ?)",
            [
                ("Python Basics", "John Doe", 0, ""),
                ("Flask Web Dev", "Miguel Grinberg", 0, ""),
                ("Clean Code", "Robert C. Martin", 1, ""),
            ],
        )
    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/api/books", methods=["GET", "POST"])
def api_books():
    conn = get_db()
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        author = (data.get("author") or "غير محدد").strip()
        read_url = (data.get("read_url") or "").strip()
        if not title:
            conn.close()
            return jsonify({"error": "Title is required"}), 400
        cur = conn.execute(
            "INSERT INTO books (title, author, borrowed, read_url) VALUES (?, ?, 0, ?)",
            (title, author, read_url),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM books WHERE id = ?", (cur.lastrowid,)).fetchone()
        conn.close()
        return jsonify({
            "id": row["id"],
            "title": row["title"],
            "author": row["author"],
            "borrowed": bool(row["borrowed"]),
            "read_url": row["read_url"],
        }), 201

    rows = conn.execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    conn.close()
    books_list = [
        {
            "id": r["id"],
            "title": r["title"],
            "author": r["author"],
            "borrowed": bool(r["borrowed"]),
            "read_url": r["read_url"],
        }
        for r in rows
    ]
    return jsonify({"books": books_list})


@app.route("/api/books/<int:book_id>/borrow", methods=["PATCH"])
def api_borrow_book(book_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Book not found"}), 404
    new_status = 0 if row["borrowed"] else 1
    conn.execute("UPDATE books SET borrowed = ? WHERE id = ?", (new_status, book_id))
    conn.commit()
    updated = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()
    return jsonify({
        "id": updated["id"],
        "title": updated["title"],
        "author": updated["author"],
        "borrowed": bool(updated["borrowed"]),
        "read_url": updated["read_url"],
    })


@app.route("/api/books/<int:book_id>", methods=["DELETE"])
def api_delete_book(book_id):
    conn = get_db()
    cur = conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return jsonify({"error": "Book not found"}), 404
    return jsonify({"deleted": True, "id": book_id})


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5050, debug=True)