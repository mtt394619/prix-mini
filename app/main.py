from contextlib import asynccontextmanager

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, db, search, scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    scheduler.start_scheduler()
    yield
    scheduler.stop_scheduler()


app = FastAPI(title="Prix-Mini", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


def render(request: Request, name: str, context: dict) -> HTMLResponse:
    context.setdefault("request", request)
    context.setdefault("api_key_set", bool(config.MISTRAL_API_KEY))
    context.setdefault("unread_alerts", db.unread_alert_count())
    return templates.TemplateResponse(request, name, context)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return render(
        request,
        "index.html",
        {
            "items": db.list_items(),
            "searches": db.recent_searches(),
            "alerts": db.list_alerts(),
        },
    )


@app.get("/search", response_class=HTMLResponse)
async def search_route(request: Request, q: str = ""):
    query = q.strip()
    if not query:
        return RedirectResponse("/", status_code=303)
    error = None
    new_offers: list[dict] = []
    used_offers: list[dict] = []
    if not config.MISTRAL_API_KEY:
        error = (
            "La clé MISTRAL_API_KEY n'est pas configurée. Copiez .env.example en .env"
            " et renseignez votre clé, puis relancez l'application."
        )
    else:
        try:
            offers = await search.search_offers(query)
            new_offers = offers["new"]
            used_offers = offers["used"]
            db.save_search(query, new_offers, used_offers)
        except RuntimeError as exc:
            error = str(exc)
        except Exception:
            error = (
                "La recherche a échoué (erreur API Mistral). Réessayez dans un instant."
            )
    return render(
        request,
        "results.html",
        {
            "query": query,
            "new_offers": new_offers,
            "used_offers": used_offers,
            "error": error,
        },
    )


@app.post("/track")
async def track(request: Request, name: str = Form(...)):
    db.track_item(name)
    return RedirectResponse("/", status_code=303)


@app.post("/items/{item_id}/check", response_class=HTMLResponse)
async def check_item(request: Request, item_id: int):
    item = db.get_item(item_id)
    if item is None:
        return RedirectResponse("/", status_code=303)
    error = None
    new_offers: list[dict] = []
    used_offers: list[dict] = []
    try:
        offers = await search.search_offers(item["name"])
        new_offers = offers["new"]
        used_offers = offers["used"]
        best_new = new_offers[0]["price"] if new_offers else None
        best_used = used_offers[0]["price"] if used_offers else None
        db.record_check(item_id, best_new, best_used)
    except Exception:
        error = "La vérification a échoué (erreur API Mistral). Réessayez dans un instant."
    return render(
        request,
        "results.html",
        {
            "query": item["name"],
            "new_offers": new_offers,
            "used_offers": used_offers,
            "error": error,
            "item": item,
            "history": db.item_history(item_id),
        },
    )


@app.post("/items/{item_id}/delete")
async def delete_item(item_id: int):
    db.delete_item(item_id)
    return RedirectResponse("/", status_code=303)


@app.post("/alerts/read")
async def alerts_read():
    db.mark_alerts_read()
    return RedirectResponse("/", status_code=303)
