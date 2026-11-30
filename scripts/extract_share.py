#!/usr/bin/env python3
"""Extract visible user/assistant text from a ChatGPT share page.

Method (do not use a browser first):
  1. Download HTML with a regular browser User-Agent (or pass an existing file).
  2. Read window.__reactRouterContext.streamController.enqueue("...") JS strings.
  3. Decode the first JSON array as a React Flight-style reference table:
       {"_5": 6}  -> key is slot 5, value is slot 6
       integers   -> pointers into the table
       -5         -> null
  4. Resolve title, default_model_slug, and linear_conversation.
  5. Keep visible user/assistant turns. Tool output is often
     "The output of this plugin was redacted." — record that, never invent it.

Usage:
  python3 extract_share.py --url URL --html-out page.html --json-out data.json
  python3 extract_share.py --from-html page.html --json-out data.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

REDACTED_TEXT = "The output of this plugin was redacted."
HIDDEN_USER_PLACEHOLDER = "Original custom instructions no longer available"

ENQUEUE_TOKEN = "streamController.enqueue("


def parse_js_string(src: str, start: int) -> tuple[str, int]:
    """Parse a double-quoted JavaScript string starting at src[start] == '\"'."""
    if start >= len(src) or src[start] != '"':
        raise ValueError("expected JS string starting with double quote")
    i = start + 1
    chars: list[str] = []
    while i < len(src):
        c = src[i]
        if c == "\\":
            if i + 1 >= len(src):
                raise ValueError("unterminated escape")
            n = src[i + 1]
            mapping = {
                "n": "\n",
                "r": "\r",
                "t": "\t",
                '"': '"',
                "'": "'",
                "\\": "\\",
                "/": "/",
                "b": "\b",
                "f": "\f",
                "v": "\v",
            }
            if n in mapping:
                chars.append(mapping[n])
                i += 2
                continue
            if n == "u" and i + 6 <= len(src):
                chars.append(chr(int(src[i + 2 : i + 6], 16)))
                i += 6
                continue
            if n == "x" and i + 4 <= len(src):
                chars.append(chr(int(src[i + 2 : i + 4], 16)))
                i += 4
                continue
            chars.append(n)
            i += 2
            continue
        if c == '"':
            return "".join(chars), i + 1
        chars.append(c)
        i += 1
    raise ValueError("unterminated JS string")


def extract_enqueue_payloads(html: str) -> list[str]:
    payloads: list[str] = []
    i = 0
    while True:
        j = html.find(ENQUEUE_TOKEN, i)
        if j < 0:
            break
        k = j + len(ENQUEUE_TOKEN)
        if k < len(html) and html[k] == '"':
            s, end = parse_js_string(html, k)
            payloads.append(s)
            i = end
        else:
            i = k + 1
    return payloads


def first_json_array(payloads: list[str]) -> list[Any]:
    for p in payloads:
        p = p.strip()
        if p.startswith("["):
            return json.loads(p)
        # Later flight chunks look like: P2562:[{}]\n
        if re.match(r"^P\d+:", p):
            continue
    raise ValueError("no JSON array payload found in enqueue() strings")


def resolve_table(arr: list[Any], x: Any, memo: dict[int, Any] | None = None) -> Any:
    """Resolve a Flight-style reference table.

    When following a pointer to a slot that already holds a primitive
    (including an integer), return that primitive and do not treat it as
    another pointer. This avoids collapsing numeric fields such as weight=1
    into unrelated slots.
    """
    if memo is None:
        memo = {}

    if isinstance(x, bool) or x is None or isinstance(x, float) or isinstance(x, str):
        return x

    if isinstance(x, int):
        if x == -5:
            return None
        if x in memo:
            return memo[x]
        if x < 0 or x >= len(arr):
            return x
        slot = arr[x]
        if isinstance(slot, (bool, float, str)) or slot is None:
            memo[x] = slot
            return slot
        if isinstance(slot, int):
            memo[x] = slot
            return slot
        memo[x] = {"__cycle__": x}
        val = resolve_table(arr, slot, memo)
        memo[x] = val
        return val

    if isinstance(x, list):
        return [resolve_table(arr, item, memo) for item in x]

    if isinstance(x, dict):
        out: dict[Any, Any] = {}
        for k, v in x.items():
            if isinstance(k, str) and k.startswith("_") and re.fullmatch(r"-?\d+", k[1:]):
                key = resolve_table(arr, int(k[1:]), memo)
            else:
                key = k
            if not isinstance(key, (str, int, float, bool)) and key is not None:
                key = str(key)
            out[key] = resolve_table(arr, v, memo)
        return out

    return x


def find_string_slot(arr: list[Any], text: str) -> int | None:
    for i, v in enumerate(arr):
        if v == text:
            return i
    return None


def download_html(url: str, timeout: int = 60) -> tuple[bytes, int, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            return data, getattr(resp, "status", 200) or 200, resp.geturl()
    except urllib.error.HTTPError as e:
        body = e.read() if e.fp else b""
        return body, e.code, url


def parts_to_text(content: Any) -> tuple[str, str | None, list[str]]:
    """Return (text, content_type, flags)."""
    flags: list[str] = []
    if not isinstance(content, dict):
        return "", None, flags
    ctype = content.get("content_type")
    chunks: list[str] = []

    parts = content.get("parts")
    if isinstance(parts, list):
        for p in parts:
            if isinstance(p, str):
                chunks.append(p)
            elif isinstance(p, dict):
                if p.get("text"):
                    chunks.append(str(p.get("text")))
                elif p.get("content_type"):
                    flags.append(f"part:{p.get('content_type')}")
                    inner = p.get("asset_pointer") or p.get("url") or p.get("name")
                    if inner:
                        chunks.append(f"[{p.get('content_type')}: {inner}]")
                    else:
                        chunks.append(f"[{p.get('content_type')}]")
                else:
                    flags.append("part:object")
            elif p is not None:
                flags.append(f"part:{type(p).__name__}")

    # code / thoughts / reasoning_recap often store body outside parts
    if ctype == "code":
        lang = content.get("language")
        body = content.get("text") or ""
        if body:
            header = f"```{lang}\n" if lang else "```\n"
            chunks.append(f"{header}{body}\n```")
            flags.append(f"code:{lang or 'unknown'}")
        elif not chunks:
            flags.append(f"code_empty:{lang or 'unknown'}")
    elif ctype == "thoughts":
        thoughts = content.get("thoughts")
        flags.append("thoughts")
        if not chunks and thoughts:
            chunks.append("[thoughts present but omitted as hidden reasoning]")
    elif ctype == "reasoning_recap":
        flags.append("reasoning_recap")
        recap = content.get("content")
        if isinstance(recap, str) and recap.strip():
            chunks.append(recap)
        elif recap not in (None, ""):
            # often a short recap string already extracted elsewhere
            pass
    elif ctype == "model_editable_context":
        flags.append("model_editable_context")
    elif ctype and ctype not in ("text", "multimodal_text"):
        flags.append(f"content_type:{ctype}")

    text = "\n".join(c for c in chunks if c is not None)
    return text, ctype, flags



def unwrap_exported_text(text: str) -> tuple[str, list[str]]:
    """Unwrap Octane private-use wrappers; do not rewrite prose."""
    notes: list[str] = []
    if not text:
        return text, notes
    # {"fallbackMarkdown": "...", "sharedWritingBlock": {...}}
    if text.startswith("\ue212") or text.startswith(""):
        payload = text[1:]
        if payload.endswith("\ue213") or payload.endswith(""):
            payload = payload[:-1]
        obj = None
        try:
            obj, _end = json.JSONDecoder().raw_decode(payload)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict):
            notes.append("octane_json_wrapper")
            block = obj.get("sharedWritingBlock")
            if isinstance(block, dict) and isinstance(block.get("content"), str) and block["content"].strip():
                notes.append("shared_writing_block")
                text = block["content"]
            elif isinstance(obj.get("fallbackMarkdown"), str) and obj["fallbackMarkdown"].strip():
                notes.append("unwrapped_fallback_markdown")
                text = obj["fallbackMarkdown"]
    if "genui" in text or "\ue200genui" in text:
        notes.append("inline_genui_marker")
    if "visualize" in text:
        notes.append("inline_visualize_marker")
    if "The output of this plugin was redacted." in text:
        notes.append("tool_output_redacted")
    return text, notes


def is_hidden(msg: dict[str, Any]) -> bool:
    meta = msg.get("metadata") if isinstance(msg.get("metadata"), dict) else {}
    if meta.get("is_visually_hidden_from_conversation") is True:
        return True
    return False


def collect_markers(text: str, flags: list[str], ctype: str | None, role: str, name: str | None) -> list[str]:
    markers = list(flags)
    if REDACTED_TEXT in (text or ""):
        markers.append("tool_output_redacted")
    if role == "tool":
        markers.append(f"tool:{name or 'unknown'}")
    lowered = text.lower() if text else ""
    for needle, tag in (
        ("```mermaid", "mermaid_block"),
        ("![](", "markdown_image"),
        ("![](", "markdown_image"),
    ):
        if needle in (text or ""):
            markers.append(tag)
    if re.search(r"!\[[^\]]*\]\(", text or ""):
        markers.append("markdown_image")
    if "```html" in lowered or "<html" in lowered:
        markers.append("html_block")
    if ctype == "code":
        markers.append("code_message")
    return sorted(set(markers))


def extract_from_array(arr: list[Any], share_url: str | None = None) -> dict[str, Any]:
    title_i = find_string_slot(arr, "title")
    model_i = find_string_slot(arr, "default_model_slug")
    lc_i = find_string_slot(arr, "linear_conversation")
    cid_i = find_string_slot(arr, "sharedConversationId")
    conv_i = find_string_slot(arr, "conversation_id")

    # Resolve well-known fields by looking at neighboring object maps is
    # brittle; instead search the resolved server data when possible.
    # Fallback: if the string "title" is followed closely by a pointer
    # stored in a parent object that maps title -> slot.
    title = None
    model = None
    conversation_id = None
    share_id = None

    # pageTitle is often a direct string after the key
    page_i = find_string_slot(arr, "pageTitle")
    if page_i is not None and page_i + 1 < len(arr) and isinstance(arr[page_i + 1], str):
        title = arr[page_i + 1]
    if model_i is not None and model_i + 1 < len(arr) and isinstance(arr[model_i + 1], str):
        model = arr[model_i + 1]
    if cid_i is not None and cid_i + 1 < len(arr) and isinstance(arr[cid_i + 1], str):
        share_id = arr[cid_i + 1]
    if conv_i is not None and conv_i + 1 < len(arr) and isinstance(arr[conv_i + 1], str):
        conversation_id = arr[conv_i + 1]
    if title_i is not None and title_i + 1 < len(arr) and isinstance(arr[title_i + 1], str):
        # sometimes the next slot is a timestamp key, not the title
        pass

    linear: list[Any] = []
    if lc_i is not None:
        # The list usually lives at the slot pointed to by objects, which
        # is often the very next array element.
        nxt = arr[lc_i + 1] if lc_i + 1 < len(arr) else None
        if isinstance(nxt, list):
            linear = resolve_table(arr, lc_i + 1)
        else:
            # search for a list of message-like dicts after this key
            for j in range(lc_i + 1, min(lc_i + 5, len(arr))):
                if isinstance(arr[j], list) and arr[j]:
                    linear = resolve_table(arr, j)
                    break

    # If title still missing, try resolved first message context later.
    if not title:
        og_i = find_string_slot(arr, "ogTitle")
        # keep None rather than the generic marketing title

    messages: list[dict[str, Any]] = []
    redacted_tools: list[dict[str, Any]] = []
    hidden_count = 0
    all_markers: list[str] = []

    for idx, node in enumerate(linear if isinstance(linear, list) else []):
        if not isinstance(node, dict):
            continue
        msg = node.get("message")
        if not isinstance(msg, dict):
            continue
        author = msg.get("author") if isinstance(msg.get("author"), dict) else {}
        role = author.get("role")
        name = author.get("name")
        content = msg.get("content")
        text, ctype, flags = parts_to_text(content)
        text, wrap_notes = unwrap_exported_text(text)
        flags.extend(wrap_notes)
        hidden = is_hidden(msg)
        if hidden:
            hidden_count += 1
        meta = msg.get("metadata") if isinstance(msg.get("metadata"), dict) else {}
        model_slug = meta.get("model_slug") or meta.get("resolved_model_slug")
        attachments = []
        if isinstance(meta.get("attachments"), list):
            for att in meta["attachments"]:
                if isinstance(att, dict):
                    attachments.append(
                        {
                            "name": att.get("name"),
                            "mime_type": att.get("mime_type"),
                            "size": att.get("size"),
                        }
                    )
        markers = collect_markers(text, flags, ctype, role or "", name)
        all_markers.extend(markers)

        rec = {
            "index": idx,
            "id": node.get("id") or msg.get("id"),
            "role": role,
            "name": name,
            "content_type": ctype,
            "hidden": hidden,
            "model": model_slug,
            "create_time": msg.get("create_time"),
            "attachments": attachments,
            "markers": markers,
            "text": text,
        }
        if REDACTED_TEXT in (text or "") or "tool_output_redacted" in markers:
            redacted_tools.append(
                {
                    "index": idx,
                    "name": name,
                    "hidden": hidden,
                    "text": text,
                }
            )
        messages.append(rec)

    visible = []
    for m in messages:
        if m["hidden"]:
            continue
        if m["role"] == "user" and (m["text"] or "").strip() == HIDDEN_USER_PLACEHOLDER:
            continue
        if m["role"] in ("user", "assistant"):
            # skip empty thought/recap shells unless they have visible text
            if m["content_type"] in ("thoughts", "reasoning_recap", "model_editable_context") and not (m["text"] or "").strip():
                continue
            if m["content_type"] in ("thoughts",):
                continue
            visible.append(m)
        # keep a compact note about visible tool redaction in flags only

    visible_user = sum(1 for m in visible if m["role"] == "user")
    visible_assistant = sum(1 for m in visible if m["role"] == "assistant")

    return {
        "ok": True,
        "share_url": share_url,
        "share_id": share_id or conversation_id,
        "conversation_id": conversation_id,
        "title": title,
        "default_model_slug": model,
        "n_nodes": len(linear) if isinstance(linear, list) else 0,
        "n_visible_user": visible_user,
        "n_visible_assistant": visible_assistant,
        "n_hidden": hidden_count,
        "n_redacted_tool": len(redacted_tools),
        "redacted_tools": redacted_tools,
        "markers": sorted(set(all_markers)),
        "visible_messages": visible,
        "all_messages_meta": [
            {
                "index": m["index"],
                "role": m["role"],
                "name": m["name"],
                "content_type": m["content_type"],
                "hidden": m["hidden"],
                "text_len": len(m["text"] or ""),
                "markers": m["markers"],
                "attachments": m["attachments"],
            }
            for m in messages
        ],
    }



def _json_script(html: str, script_id: str) -> Any | None:
    m = re.search(
        rf'<script[^>]*id="{re.escape(script_id)}"[^>]*type="application/json"[^>]*>(.*?)</script>',
        html,
        re.S,
    )
    if not m:
        m = re.search(
            rf'<script[^>]*type="application/json"[^>]*id="{re.escape(script_id)}"[^>]*>(.*?)</script>',
            html,
            re.S,
        )
    if not m:
        return None
    return json.loads(m.group(1))


def _octane_message_text(msg: dict[str, Any]) -> tuple[str, list[str]]:
    flags: list[str] = []
    role = msg.get("role")
    content = msg.get("content")
    text = content if isinstance(content, str) else ""
    source = msg.get("source") if isinstance(msg.get("source"), dict) else None
    if source:
        dil = source.get("dil") if isinstance(source.get("dil"), dict) else None
        if dil:
            flags.append("dil_genui")
            if dil.get("renderer"):
                flags.append(f"dil_renderer:{dil.get('renderer')}")
            comps = dil.get("requiredComponents") or []
            for c in comps:
                flags.append(f"dil_component:{c}")
            fb = dil.get("fallbackMarkdown")
            if isinstance(fb, str) and fb.strip():
                if not text.strip():
                    text = fb
                flags.append("dil_fallback_markdown")
            if dil.get("code"):
                flags.append("dil_code_present")
            if (dil.get("status") or "") in ("pending",):
                flags.append("dil_status_pending")
        md = source.get("markdown")
        if isinstance(md, str) and md.strip() and not text.strip():
            text = md
    if msg.get("renderedHtml"):
        flags.append("rendered_html_present")
        rh = msg["renderedHtml"]
        if isinstance(rh, str):
            if "<img" in rh.lower():
                flags.append("rendered_html_img")
            if "<svg" in rh.lower():
                flags.append("rendered_html_svg")
    return text, flags


def extract_from_octane(html: str, share_url: str | None = None) -> dict[str, Any]:
    transcript = _json_script(html, "octane-conversation-transcript")
    web = _json_script(html, "__WEB_MOBILE_DATA__")
    if not transcript and not web:
        raise ValueError("octane markers found but transcript/web JSON missing")

    title = None
    share_id = None
    messages_src: list[dict[str, Any]] = []
    if web and isinstance(web.get("conversation"), dict):
        conv = web["conversation"]
        title = conv.get("title") or (conv.get("sharedContent") or {}).get("title")
        share_id = ((conv.get("sharedContent") or {}).get("analyticsMetadata") or {}).get("shareId")
        sc = conv.get("sharedContent") or {}
        share_id = share_id or (sc.get("source") or {}).get("id")
        if isinstance(conv.get("messages"), list):
            messages_src = conv["messages"]
    if not messages_src and transcript and isinstance(transcript.get("rows"), list):
        # rebuild from rows
        for row in transcript["rows"]:
            frame = row.get("frame") or {}
            source = row.get("source") or {}
            role = frame.get("role")
            if role == "user":
                messages_src.append(
                    {
                        "id": frame.get("id") or row.get("key"),
                        "role": "user",
                        "content": frame.get("text") or "",
                        "attachments": frame.get("attachments") or frame.get("fileAttachments") or [],
                    }
                )
            elif role == "assistant":
                messages_src.append(
                    {
                        "id": frame.get("id") or source.get("messageId") or row.get("key"),
                        "role": "assistant",
                        "content": source.get("markdown") or "",
                        "source": source,
                        "reasoningSummary": (frame.get("sourceReasoning") or {}).get("text")
                        if isinstance(frame.get("sourceReasoning"), dict)
                        else None,
                    }
                )

    visible: list[dict[str, Any]] = []
    redacted_tools: list[dict[str, Any]] = []
    all_markers: list[str] = ["html_format:octane"]
    meta_all: list[dict[str, Any]] = []
    for idx, msg in enumerate(messages_src):
        role = msg.get("role")
        text, flags = _octane_message_text(msg)
        text, wrap_notes = unwrap_exported_text(text)
        flags.extend(wrap_notes)
        markers = collect_markers(text, flags, "text", role or "", None)
        if role == "tool" or REDACTED_TEXT in (text or ""):
            markers.append("tool_output_redacted" if REDACTED_TEXT in (text or "") else "tool")
            redacted_tools.append({"index": idx, "name": msg.get("name"), "hidden": False, "text": text})
        attachments = []
        atts = msg.get("attachments") or msg.get("fileAttachments") or []
        if isinstance(atts, list):
            for att in atts:
                if isinstance(att, dict):
                    attachments.append(
                        {
                            "name": att.get("name") or att.get("filename") or att.get("title"),
                            "mime_type": att.get("mime_type") or att.get("mimeType") or att.get("contentType"),
                            "size": att.get("size"),
                        }
                    )
                elif isinstance(att, str):
                    attachments.append({"name": att, "mime_type": None, "size": None})
        rec = {
            "index": idx,
            "id": msg.get("id"),
            "role": role,
            "name": msg.get("name"),
            "content_type": "text",
            "hidden": False,
            "model": None,
            "create_time": None,
            "attachments": attachments,
            "markers": markers,
            "text": text,
            "reasoning_summary": msg.get("reasoningSummary"),
        }
        all_markers.extend(markers)
        meta_all.append(
            {
                "index": idx,
                "role": role,
                "name": msg.get("name"),
                "content_type": "text",
                "hidden": False,
                "text_len": len(text or ""),
                "markers": markers,
                "attachments": attachments,
            }
        )
        if role in ("user", "assistant"):
            visible.append(rec)

    # title fallback from <title>
    if not title:
        tm = re.search(r"<title>([^<]*)</title>", html)
        if tm:
            raw_t = tm.group(1).strip()
            if raw_t and "ChatGPT" not in raw_t or True:
                title = re.sub(r"^ChatGPT\s*[-–—]\s*", "", raw_t)

    return {
        "ok": True,
        "html_format": "octane",
        "share_url": share_url,
        "share_id": share_id,
        "conversation_id": share_id,
        "title": title,
        "default_model_slug": None,
        "model_slug_note": "该分享页为 Octane/unauth-mweb 前端，页面数据中未披露 default_model_slug",
        "n_nodes": len(messages_src),
        "n_visible_user": sum(1 for m in visible if m["role"] == "user"),
        "n_visible_assistant": sum(1 for m in visible if m["role"] == "assistant"),
        "n_hidden": 0,
        "n_redacted_tool": len(redacted_tools),
        "redacted_tools": redacted_tools,
        "markers": sorted(set(all_markers)),
        "visible_messages": visible,
        "all_messages_meta": meta_all,
    }



def extract_from_html(html: str, share_url: str | None = None) -> dict[str, Any]:
    # Two frontends appear for the same /share/ URL (A/B):
    #   - classic React Router Flight stream (enqueue)
    #   - Octane/unauth-mweb (octane-conversation-transcript JSON)
    if "streamController.enqueue(" in html:
        pass
    elif "octane-conversation-transcript" in html or 'id="__WEB_MOBILE_DATA__"' in html:
        try:
            data = extract_from_octane(html, share_url=share_url)
            data["n_payloads"] = 0
            return data
        except Exception as e:
            return {
                "ok": False,
                "share_url": share_url,
                "error": f"octane frontend parse failed: {e}",
                "html_len": len(html),
            }
    else:
        snippet = html[:400].replace("\n", " ")
        return {
            "ok": False,
            "share_url": share_url,
            "error": "no streamController.enqueue() or octane transcript in HTML (page may be blocked, login-walled, or not a share page)",
            "html_len": len(html),
            "snippet": snippet,
        }
    payloads = extract_enqueue_payloads(html)
    try:
        arr = first_json_array(payloads)
    except Exception as e:
        return {
            "ok": False,
            "share_url": share_url,
            "error": f"failed to parse enqueue JSON array: {e}",
            "n_payloads": len(payloads),
            "payload_lens": [len(p) for p in payloads],
        }
    data = extract_from_array(arr, share_url=share_url)
    data["html_format"] = "react_router_flight"
    data["n_payloads"] = len(payloads)
    return data


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url")
    p.add_argument("--from-html")
    p.add_argument("--html-out")
    p.add_argument("--json-out")
    p.add_argument("--timeout", type=int, default=60)
    args = p.parse_args(argv)

    if not args.url and not args.from_html:
        p.error("provide --url or --from-html")

    html_text = None
    status = None
    final_url = args.url
    if args.from_html:
        html_text = Path(args.from_html).read_text(encoding="utf-8", errors="replace")
    if args.url and html_text is None:
        raw, status, final_url = download_html(args.url, timeout=args.timeout)
        try:
            html_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            html_text = raw.decode("utf-8", errors="replace")
        if args.html_out:
            Path(args.html_out).write_bytes(raw)

    result = extract_from_html(html_text, share_url=args.url or final_url)
    if status is not None and not result.get("ok"):
        result["http_status"] = status
    if status is not None:
        result["http_status"] = status

    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
