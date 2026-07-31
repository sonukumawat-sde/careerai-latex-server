"""
CareerAI LaTeX Compile Server
- POST /compile: LaTeX code bhejo -> PDF wapas milega
- GET /health: server zinda hai check
"""
import os
import subprocess
import tempfile
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI(title="CareerAI Resume Compiler")


class CompileRequest(BaseModel):
    latex: str


@app.get("/")
def root():
    return {"status": "CareerAI LaTeX server is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/compile")
def compile_latex(req: CompileRequest):
    if not req.latex or len(req.latex.strip()) == 0:
        raise HTTPException(status_code=400, detail="LaTeX code khali hai")

    job_id = str(uuid.uuid4())[:8]
    work_dir = os.path.join(tempfile.gettempdir(), f"resume_{job_id}")
    os.makedirs(work_dir, exist_ok=True)

    tex_path = os.path.join(work_dir, "resume.tex")
    pdf_path = os.path.join(work_dir, "resume.pdf")

    cls_src = os.path.join(os.path.dirname(__file__), "templates", "resume.cls")
    if os.path.exists(cls_src):
        subprocess.run(["cp", cls_src, work_dir], check=False)

    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(req.latex)

    try:
        for _ in range(2):
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "resume.tex"],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=60,
            )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="Compile timeout (60s)")

    if not os.path.exists(pdf_path):
        log = result.stdout[-1500:] if result.stdout else "No output"
        raise HTTPException(status_code=500, detail=f"PDF nahi bana. Log: {log}")

    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    subprocess.run(["rm", "-rf", work_dir], check=False)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=resume.pdf"},
    )
