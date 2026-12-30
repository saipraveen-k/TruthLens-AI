import asyncio
import io
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from pypdf import PdfWriter
from samples import REPORT, RUMOUR

from app.routes import analyze
from app.services import web_scraper
from app.utils.validators import InputError


def test_anyone_can_check_text_and_nothing_is_saved_for_them(client):
    result = client.post("/analyze/text", json={"text": REPORT}).json()
    assert result["article_id"] is None


def test_checking_the_same_text_twice_works(client, signed_in):
    first = client.post("/analyze/text", json={"text": REPORT}, headers=signed_in).json()
    second = client.post("/analyze/text", json={"text": REPORT}, headers=signed_in).json()
    assert first["credibility_score"] == second["credibility_score"]
    assert first["article_id"] != second["article_id"]
    assert client.get("/analyze/history", headers=signed_in).json()["total"] == 2


def test_history_can_be_opened_and_deleted_by_its_owner_only(client, signed_in):
    saved = client.post("/analyze/text", json={"text": RUMOUR, "title": "A cure"}, headers=signed_in).json()
    address = f"/analyze/article/{saved['article_id']}"
    other = {"name": "Ben", "email": "ben@example.com", "password": "only-for-this-test"}
    stranger = {"Authorization": f"Bearer {client.post('/auth/register', json=other).json()['access_token']}"}

    assert client.get(address).status_code == 401
    assert client.get(address, headers=stranger).status_code == 404
    assert client.delete(address, headers=stranger).status_code == 404
    opened = client.get(address, headers=signed_in).json()
    assert opened["source_info"]["title"] == "A cure" and opened["explanation"] == saved["explanation"]
    assert client.delete(address, headers=signed_in).status_code == 204
    assert client.get("/analyze/history", headers=signed_in).json() == {"articles": [], "total": 0}


def test_accounts(client, signed_in):
    account = {"name": "Asha", "email": "ASHA@example.com", "password": "only-for-this-test"}
    assert client.post("/auth/register", json=account).status_code == 400
    assert client.post("/auth/login", json={**account, "password": "wrong-password"}).status_code == 401
    assert client.post("/auth/login", json=account).json()["user"]["name"] == "Asha"
    assert client.get("/auth/me", headers=signed_in).json()["email"] == "asha@example.com"
    assert client.get("/auth/me", headers={"Authorization": "Bearer made-up"}).status_code == 401
    assert client.post("/auth/register", json={**account, "email": "c@example.com", "password": "short"}).status_code == 422


def test_sources(client, signed_in):
    assert client.get("/sources/news.bbc.co.uk").json()["domain_name"] == "bbc.co.uk"
    assert client.get("/sources/nobody.example").status_code == 404
    overview = client.get("/sources/stats/overview").json()
    assert overview["total_sources"] == sum(overview["reliability_distribution"].values()) == sum(overview["bias_distribution"].values())
    assert client.get("/sources/top/unreliable").json()[0]["domain_name"] == "infowars.com"
    assert client.post("/sources/", json={"domain_name": "x.com"}, headers=signed_in).status_code == 403


def test_a_known_site_changes_the_score_and_an_unknown_one_does_not(client, monkeypatch):
    def score(domain):
        async def article(url):
            return {"title": "Bus line", "author": None, "publish_date": None, "content": REPORT, "url": url, "domain": domain}

        monkeypatch.setattr(analyze, "extract_article", article)
        return client.post("/analyze/url", json={"url": f"https://{domain}/a"}).json()

    plain = client.post("/analyze/text", json={"text": REPORT}).json()["credibility_score"]
    assert score("nobody.example")["credibility_score"] == plain
    known = score("infowars.com")
    assert known["credibility_score"] < plain
    assert known["source_info"]["reliability_score"] == 12.4 and known["source_reliability"] == "Very Low"


def pdf(text=""):
    writer = PdfWriter()
    writer.add_blank_page(300, 300)
    file = io.BytesIO()
    writer.write(file)
    return file.getvalue()


@pytest.mark.parametrize("content, reason", [
    (b"hello", "isn't a PDF"),
    (b"%PDF-1.7 broken", "couldn't be read"),
    (pdf(), "no text"),
    (b"%PDF-" + b"0" * (10 * 1024 * 1024), "too large"),
])
def test_unusable_files_are_refused_with_a_reason(client, content, reason):
    response = client.post("/analyze/pdf", files={"file": ("a.pdf", content)})
    assert response.status_code == 400 and reason in response.json()["detail"]


@pytest.mark.parametrize("url", [
    "http://localhost/", "http://127.0.0.1/", "http://169.254.169.254/latest/meta-data", "http://10.0.0.5/", "http://[::1]/",
    "http://[::ffff:127.0.0.1]/", "file:///etc/passwd", "http://user:pass@example.com/", "https://example.com:5432/", "nonsense",
])
def test_the_server_will_not_open_private_addresses(client, url):
    assert client.post("/analyze/url", json={"url": url}).status_code == 400


def test_a_name_that_leads_to_this_computer_is_refused():
    async def resolve():
        await web_scraper.PublicOnlyResolver().resolve("localhost", 80)

    with pytest.raises(OSError):
        asyncio.run(resolve())


def test_a_redirect_to_a_private_address_is_refused(monkeypatch):
    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/")
            self.end_headers()

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Redirect)
    threading.Thread(target=server.handle_request, daemon=True).start()
    first, real = f"http://127.0.0.1:{server.server_port}/", web_scraper.check_url
    monkeypatch.setattr(web_scraper, "check_url", lambda url: url if url == first else real(url))
    with pytest.raises(InputError, match="public"):
        asyncio.run(web_scraper.fetch_page(first))
    server.server_close()


def test_an_article_is_read_from_its_page_without_opening_anything_else(monkeypatch):
    def refuse(self, method, url, **_):
        raise AssertionError(f"opened {url}")

    monkeypatch.setattr("requests.Session.request", refuse)
    paragraphs = "".join(f"<p>{s}.</p>" for s in REPORT.split(". "))
    image = '<meta property="og:image" content="http://169.254.169.254/a.png">'
    html = f"<html><head><title>Bus line extended</title>{image}</head><body><nav>Menu</nav><article>{paragraphs}</article></body></html>"
    article = web_scraper.read_article(html, "https://example.com/bus")
    assert article["title"] == "Bus line extended"
    assert "48 million" in article["content"] and "Menu" not in article["content"]
