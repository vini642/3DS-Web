from flask import Flask, request
import requests
from bs4 import BeautifulSoup, Comment
from urllib.parse import urljoin, quote
import re

app = Flask(__name__)

# =========================================================
# CONFIG
# =========================================================

PORT = 8080

HEADERS = {
    "User-Agent":
    "Mozilla/5.0 (Nintendo 3DS; U; ; en)"
}

# =========================================================
# COMMON CLEANUP
# =========================================================

def common_cleanup(soup, base_url, mode):

    # -----------------------------------------------------
    # REMOVE COMMENTS
    # -----------------------------------------------------

    comments = soup.find_all(
        string=lambda text: isinstance(text, Comment)
    )

    for c in comments:
        c.extract()

    # -----------------------------------------------------
    # REMOVE JS EVENTS / BAD ATTRIBUTES
    # -----------------------------------------------------

    for tag in soup.find_all(True):

        attrs = dict(tag.attrs)

        for attr in list(attrs.keys()):

            attr_lower = attr.lower()

            if attr_lower.startswith("on"):
                del tag.attrs[attr]

            elif attr_lower in [
                "srcset",
                "fetchpriority",
                "decoding",
                "loading",
                "sizes"
            ]:
                del tag.attrs[attr]

    # -----------------------------------------------------
    # REWRITE LINKS
    # -----------------------------------------------------

    for a in soup.find_all("a", href=True):

        full_url = urljoin(base_url, a["href"])

        a["href"] = (
            "/go?q="
            + quote(full_url, safe="")
            + "&mode="
            + mode
        )

    # -----------------------------------------------------
    # REWRITE IMAGES
    # -----------------------------------------------------

    for img in soup.find_all("img", src=True):

        img["src"] = urljoin(base_url, img["src"])

        img["width"] = "300"

        if not img.get("alt"):
            img["alt"] = "[image]"

    # -----------------------------------------------------
    # REWRITE CSS FILES
    # -----------------------------------------------------

    for link in soup.find_all("link", href=True):

        link["href"] = urljoin(base_url, link["href"])

    return soup

# =========================================================
# ACCURATE MODE
# =========================================================

def simplify_accurate(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    # Remove only dangerous/heavy stuff
    for tag in soup([
        "script",
        "iframe",
        "video",
        "audio",
        "canvas",
        "embed",
        "object"
    ]):
        tag.decompose()

    soup = common_cleanup(
        soup,
        base_url,
        "accurate"
    )

    style = soup.new_tag("style")

    style.string = """
    html {
        overflow-x: hidden !important;
    }

    body {
        margin: 0 !important;
        padding: 6px !important;

        overflow-x: hidden !important;

        background: #1b1b1b !important;
        color: #e0e0e0 !important;

        line-height: 1.4 !important;
    }

    img {
        max-width: 100% !important;
        height: auto !important;
        image-rendering: auto;
    }

    * {
        box-sizing: border-box !important;
    }

    iframe,
    video,
    audio,
    canvas {
        display: none !important;
    }

    a {
        color: #7db7ff !important;
    }
    """

    inject_style(soup, style)

    return str(soup)

# =========================================================
# FAST MODE
# =========================================================

def simplify_fast(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    for tag in soup([
        "script",
        "iframe",
        "video",
        "audio",
        "canvas",
        "embed",
        "object",
        "svg",
        "source",
        "picture"
    ]):
        tag.decompose()

    soup = common_cleanup(
        soup,
        base_url,
        "fast"
    )

    # Remove animations/transitions
    style = soup.new_tag("style")

    style.string = """
    body {

        background: #1b1b1b !important;
        color: #e0e0e0 !important;

        overflow-x: hidden !important;

        line-height: 1.4 !important;
    }

    img {

        max-width: 100% !important;
        height: auto !important;
    }

    * {

        box-sizing: border-box !important;

        animation: none !important;
        transition: none !important;
    }

    a {
        color: #7db7ff !important;
    }
    """

    inject_style(soup, style)

    return str(soup)

# =========================================================
# RETRO MODE
# =========================================================

def simplify_retro(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    # Remove almost everything
    for tag in soup([
        "script",
        "style",
        "iframe",
        "video",
        "audio",
        "canvas",
        "svg",
        "embed",
        "object",
        "picture",
        "source"
    ]):
        tag.decompose()

    soup = common_cleanup(
        soup,
        base_url,
        "retro"
    )

    # Remove most images
    imgs = soup.find_all("img")

    for i, img in enumerate(imgs):

        if i > 3:
            img.decompose()

    style = soup.new_tag("style")

    style.string = """
    body {

        background: white !important;
        color: black !important;

        font-family: sans-serif !important;

        padding: 8px !important;

        line-height: 1.5 !important;
    }

    img {

        max-width: 100% !important;
        height: auto !important;
    }

    a {

        color: blue !important;
    }
    """

    inject_style(soup, style)

    return str(soup)

# =========================================================
# READING MODE
# =========================================================

def simplify_reading(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    # Remove junk
    for tag in soup([
        "script",
        "style",
        "iframe",
        "video",
        "audio",
        "canvas",
        "svg",
        "nav",
        "footer",
        "aside",
        "form",
        "header"
    ]):
        tag.decompose()

    soup = common_cleanup(
        soup,
        base_url,
        "reading"
    )

    # Extract article-like content
    content = []

    for tag in soup.find_all([
        "h1",
        "h2",
        "h3",
        "p",
        "img",
        "pre",
        "code",
        "ul",
        "ol"
    ]):

        content.append(str(tag))

    article_html = "".join(content)

    new_html = f"""
    <html>

    <head>

    <meta name="viewport"
          content="width=980,initial-scale=0.32">

    <style>

    body {{

        background: #1b1b1b;
        color: #e0e0e0;

        font-family: sans-serif;

        padding: 10px;

        line-height: 1.6;

        max-width: 700px;

        margin: auto;
    }}

    img {{

        max-width: 100%;
        height: auto;
    }}

    a {{

        color: #7db7ff;
    }}

    </style>

    </head>

    <body>

    {article_html}

    </body>

    </html>
    """

    return new_html

# =========================================================
# IMAGE SAVER MODE
# =========================================================

def simplify_imagesaver(html, base_url):

    soup = BeautifulSoup(html, "html.parser")

    # Remove ALL heavy stuff
    for tag in soup([
        "script",
        "style",
        "iframe",
        "video",
        "audio",
        "canvas",
        "svg",
        "embed",
        "object",
        "picture",
        "source",
        "img"
    ]):
        tag.decompose()

    soup = common_cleanup(
        soup,
        base_url,
        "imagesaver"
    )

    style = soup.new_tag("style")

    style.string = """
    body {

        background: white !important;
        color: black !important;

        font-family: sans-serif !important;

        padding: 8px !important;

        line-height: 1.5 !important;
    }

    a {

        color: blue !important;
    }
    """

    inject_style(soup, style)

    return str(soup)

# =========================================================
# STYLE INJECTOR
# =========================================================

def inject_style(soup, style):

    if soup.head:

        soup.head.insert(0, style)

    else:

        head = soup.new_tag("head")

        head.append(style)

        if soup.html:
            soup.html.insert(0, head)
        else:
            soup.insert(0, head)

# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():

    return """
    <!DOCTYPE html>

    <html>

    <head>

        <title>3DS Web</title>

        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">

        <style>

        body {

            background: #1b1b1b;

            color: #e0e0e0;

            font-family: sans-serif;

            margin: 0;
            padding: 10px;
        }

        .box {

            background: #2b2b2b;

            padding: 10px;

            border-radius: 10px;

            max-width: 500px;

            margin: auto;
        }

        input,
        select {

            width: 100%;

            box-sizing: border-box;

            padding: 10px;

            margin-top: 10px;

            font-size: 16px;

            background: #111;

            color: white;

            border: 1px solid #555;
        }

        button {

            width: 100%;

            margin-top: 10px;

            padding: 10px;

            font-size: 16px;

            background: #3b82f6;

            color: white;

            border: none;

            border-radius: 6px;
        }

        </style>

    </head>

    <body>

        <div class="box">

            <h1>3DS Web</h1>

            <p>
                Lightweight web proxy for Nintendo 3DS
            </p>

            <form action="/go">

                <input
                    name="q"
                    placeholder="Search or URL"
                    autocomplete="off">

                <select name="mode">

                    <option value="accurate">
                        Accurate
                    </option>

                    <option value="fast">
                        Fast
                    </option>

                    <option value="retro">
                        Retro
                    </option>

                    <option value="reading">
                        Reading
                    </option>

                    <option value="imagesaver">
                        Image Saver
                    </option>

                </select>

                <button type="submit">
                    Go
                </button>

            </form>

        </div>

    </body>

    </html>
    """

# =========================================================
# PROXY ROUTE
# =========================================================

@app.route("/go")
def go():

    q = request.args.get("q", "")
    mode = request.args.get("mode", "accurate")

    if q.strip() == "":

        return "<h1>Empty Search</h1>"

    # Search handling
    if "." not in q:

        q = (
            "https://html.duckduckgo.com/html/?q="
            + quote(q)
        )

    elif not q.startswith("http"):

        q = "https://" + q

    try:

        r = requests.get(
            q,
            headers=HEADERS,
            timeout=15
        )

        html = r.text

        # -------------------------------------------------
        # MODES
        # -------------------------------------------------

        if mode == "accurate":

            html = simplify_accurate(
                html,
                q
            )

        elif mode == "fast":

            html = simplify_fast(
                html,
                q
            )

        elif mode == "retro":

            html = simplify_retro(
                html,
                q
            )

        elif mode == "reading":

            html = simplify_reading(
                html,
                q
            )

        elif mode == "imagesaver":

            html = simplify_imagesaver(
                html,
                q
            )

        print(html)

        return html

    except Exception as e:

        return f"""
        <html>

        <body style="
            background:#1b1b1b;
            color:white;
            font-family:sans-serif;
            padding:10px;
        ">

        <h1>Error</h1>

        <p>{e}</p>

        </body>

        </html>
        """

# =========================================================
# RUN SERVER
# =========================================================

app.run(
    host="0.0.0.0",
    port=PORT,
    debug=True
)