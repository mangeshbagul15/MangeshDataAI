import webbrowser
import threading
import uvicorn


def _open_browser():
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    print("Starting MangeshDataAI — ClayReel Studio on http://127.0.0.1:8000")
    threading.Timer(1.2, _open_browser).start()
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)
