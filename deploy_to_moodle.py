#!/usr/bin/env python3
import os
import glob
import requests
from pathlib import Path

MOODLE_URL = os.environ["MOODLE_URL"].rstrip("/")
TOKEN = os.environ["MOODLE_TOKEN"]
COURSE_ID = os.environ["COURSE_ID"]

if not all([MOODLE_URL, TOKEN, COURSE_ID]):
    print("ERROR: Faltan MOODLE_URL, MOODLE_TOKEN o COURSE_ID")
    exit(1)

WS_URL = f"{MOODLE_URL}/webservice/rest/server.php"

def moodle_call(function, **kwargs):
    params = {'wstoken': TOKEN, 'moodlewsrestformat': 'json', 'wsfunction': function, **kwargs}
    r = requests.post(WS_URL, data=params)
    r.raise_for_status()
    data = r.json()
    if isinstance(data, dict) and data.get("exception"):
        raise Exception(data["message"])
    return data

def main():
    print("Generando sitio con MkDocs...")
    os.system("mkdocs build")

    html_files = sorted(glob.glob("site/**/*.html", recursive=True))
    if not html_files:
        print("ERROR: No se generaron archivos HTML")
        exit(1)

    # Obtener o crear Book
    books = moodle_call("mod_book_get_books_by_courses", courseids=[COURSE_ID])
    if books.get("books"):
        book_id = books["books"][0]["id"]
        print(f"Book existente encontrado (ID: {book_id})")
    else:
        result = moodle_call("mod_book_create_book",
                                courseid=COURSE_ID,
                                name="Curso CI/CD Markdown → Moodle",
                                summary="Generado automáticamente por GitHub Actions")
        book_id = result["bookid"]
        print(f"Book creado (ID: {book_id})")

    # Limpiar capítulos anteriores (sandbox)
    chapters = moodle_call("mod_book_get_chapters", bookid=book_id).get("chapters", [])
    for ch in chapters:
        if ch["title"] != "Introducción":
            moodle_call("mod_book_delete_chapter", chapterid=ch["id"])

    # Subir capítulos
    for i, html_file in enumerate(html_files):
        rel = Path(html_file).relative_to("site")
        title = rel.stem.replace("-", " ").title()
        if title == "Index": title = "Inicio"
        with open(html_file, "r", encoding="utf-8") as f:
            content = f.read()
        moodle_call("mod_book_add_chapter",
                    bookid=book_id,
                    title=title,
                    content=content,
                    section=i+1)
        print(f"Capítulo subido: {title}")

    print(f"¡DESPLIEGUE EXITOSO en Moodle! Curso ID: {COURSE_ID}")

if __name__ == "__main__":
    main()
