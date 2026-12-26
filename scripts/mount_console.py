from pathlib import Path

main_path = Path("backend/api/main.py")
src = main_path.read_text(encoding="utf-8")

if "/console" not in src:
    import_line = "from fastapi.responses import FileResponse"
    if import_line not in src:
        src = src.replace(
            "from fastapi import FastAPI, Depends",
            "from fastapi import FastAPI, Depends\nfrom fastapi.responses import FileResponse",
            1,
        )
    route_block = """
@app.get("/console", include_in_schema=False)
def operator_console():
    console_path = Path(__file__).resolve().parents[2] / "frontend" / "admin-dashboard" / "index.html"
    return FileResponse(console_path)
"""
    if "from pathlib import Path" not in src:
        src = src.replace(
            "from fastapi import FastAPI, Depends",
            "from pathlib import Path\nfrom fastapi import FastAPI, Depends",
            1,
        )
    anchor = '@app.get("/health")'
    if anchor in src:
        src = src.replace(anchor, route_block.lstrip() + "\n" + anchor, 1)
    else:
        src = src + route_block
    main_path.write_text(src, encoding="utf-8")

test_path = Path("tests/test_api.py")
tsrc = test_path.read_text(encoding="utf-8")
if "def test_console_route" not in tsrc:
    tsrc += """
def test_console_route():
    res = client.get("/console")
    assert res.status_code == 200
    assert "CognixFlow AI" in res.text
"""
    test_path.write_text(tsrc, encoding="utf-8")
