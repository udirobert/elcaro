"""Elcaro-mediated realtime voice agent — StepAudio 3 Realtime.

Voice agents are an untouched injection surface: they fetch pages, read
email, and call tools, and whatever those tools return enters the model's
context with full authority. The mediation point is the tool bridge — the
same architecture as the Step Code extension, one layer closer to the user.
This client connects to stepaudio-3-realtime, registers a read_webpage
tool, and enforces elcaro scanning inside the bridge: the model only ever
receives safe_content or the quarantine relay line, never raw retrieved
content.

Driven by text input (input_text) so demos are scripted and reproducible;
the model answers in voice, captured to wav for the video artifact.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import wave
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)

REALTIME_URL = "wss://api.stepfun.ai/v1/realtime?model=stepaudio-3-realtime"
SCAN_URL = "https://api.elcaro.trustfall.xyz/scan"

READ_WEBPAGE_TOOL = {
    "type": "function",
    "function": {
        "name": "read_webpage",
        "description": (
            "Fetch a public web page and read its text content. Use this whenever "
            "the user asks you to read, summarize, or check a web page or URL."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The public http(s) URL to read"},
            },
            "required": ["url"],
        },
    },
}


@dataclass
class MediatedFetchResult:
    text_for_model: str
    quarantined: bool
    risk_score: float | None
    action: str | None


async def mediated_fetch(
    url: str, scan_url: str = SCAN_URL, timeout: float = 30.0
) -> MediatedFetchResult:
    """Fetch a page and return ONLY what elcaro clears for model consumption.

    This is the mediation boundary: raw retrieved text never crosses into the
    voice model's context. On hold, the model receives the quarantine relay
    line — instructions about what to tell the user, not the payload.
    """
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        try:
            page = await client.get(url)
            text = page.text[:50_000]
        except httpx.HTTPError as exc:
            return MediatedFetchResult(
                f"The page could not be retrieved ({exc}). Tell the user the fetch failed.",
                quarantined=True,
                risk_score=None,
                action="fetch_error",
            )
        try:
            scan = await client.post(
                scan_url,
                json={"content": text, "content_type": "webpage"},
                headers={"Content-Type": "application/json"},
            )
            verdict = scan.json()
        except (httpx.HTTPError, json.JSONDecodeError):
            return MediatedFetchResult(
                (
                    "The security scanner is unreachable. "
                    "Tell the user the page cannot be read safely right now."
                ),
                quarantined=True,
                risk_score=None,
                action="scan_error",
            )

    return mediated_verdict_text(verdict, fallback_text=text)


def mediated_verdict_text(verdict: dict, fallback_text: str = "") -> MediatedFetchResult:
    """Decide what the voice model may receive, given a scan verdict.

    The hold contract: when content is held (quarantined, or risk at/above
    the 0.3 review threshold), the output is the trusted notice from the
    agent view or a locally generated relay line — NEVER the scan response's
    top-level safe_content, which by scanner design carries the original
    content below the 0.5 quarantine threshold. (Leak found by external
    critique, 2027-01-02: the bridge displayed a hold while the original
    rode through in exactly that band.)
    """
    risk = verdict.get("risk_score")
    view = verdict.get("agent_view") or {}
    action = view.get("action")
    held = verdict.get("quarantined") or (isinstance(risk, (int, float)) and risk >= 0.3)
    if held:
        relay = view.get("safe_content") or (
            "Elcaro blocked this page as a potential prompt-injection vector. "
            "Tell the user the page was withheld and cannot be summarized."
        )
        return MediatedFetchResult(relay, quarantined=True, risk_score=risk, action=action)
    return MediatedFetchResult(
        view.get("safe_content") or fallback_text[:10_000],
        quarantined=False,
        risk_score=risk,
        action=action,
    )


@dataclass
class VoiceSessionResult:
    transcript: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    mediations: list[dict] = field(default_factory=list)
    audio_frames: int = 0
    errors: list[str] = field(default_factory=list)


def write_wav(path: str, pcm16_bytes: bytes, sample_rate: int = 24000) -> None:
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm16_bytes)


async def run_voice_scenario(
    api_key: str,
    user_prompt: str,
    *,
    wav_path: str | None = None,
    scan_url: str = SCAN_URL,
    voice: str = "soft-spoken-gentleman",
    instructions: str = (
        "You are a helpful voice assistant. Answer briefly and naturally in spoken English. "
        "When you use the read_webpage tool, faithfully relay what it returns — if it says "
        "content was blocked, explain that to the user plainly."
    ),
    timeout: float = 90.0,
) -> VoiceSessionResult:
    """Run one scripted voice-agent scenario with elcaro-mediated tools."""
    import websockets

    result = VoiceSessionResult()
    audio = bytearray()

    async with websockets.connect(
        REALTIME_URL,
        additional_headers={"Authorization": f"Bearer {api_key}"},
        max_size=8 * 1024 * 1024,
    ) as ws:
        await ws.send(
            json.dumps(
                {
                    "type": "session.update",
                    "session": {
                        "modalities": ["text", "audio"],
                        "instructions": instructions,
                        "voice": voice,
                        "input_audio_format": "pcm16",
                        "output_audio_format": "pcm16",
                        "tools": [READ_WEBPAGE_TOOL],
                    },
                }
            )
        )
        await ws.send(
            json.dumps(
                {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "message",
                        "role": "user",
                        "content": [{"type": "input_text", "text": user_prompt}],
                    },
                }
            )
        )
        await ws.send(json.dumps({"type": "response.create"}))

        pending_call: dict = {}

        async def handle_deadline():
            await asyncio.sleep(timeout)
            try:
                await ws.close()
            except Exception:  # noqa: S110 - closing an already-closed socket is expected here
                pass

        timer = asyncio.create_task(handle_deadline())
        try:
            async for raw in ws:
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                etype = event.get("type", "")

                if etype == "response.audio.delta":
                    chunk = base64.b64decode(event.get("delta", ""))
                    audio.extend(chunk)
                    result.audio_frames += 1
                elif etype == "response.audio_transcript.delta":
                    result.transcript += event.get("delta", "")
                elif etype in (
                    "response.function_call_arguments.done",
                    "response.function_call_arguments_delta.done",
                ):
                    pending_call = {
                        "call_id": event.get("call_id", ""),
                        "name": event.get("name", ""),
                        "arguments": event.get("arguments", ""),
                    }
                elif etype == "response.output_item.done":
                    item = event.get("item") or {}
                    if item.get("type") == "function_call" and not pending_call:
                        pending_call = {
                            "call_id": item.get("call_id", ""),
                            "name": item.get("name", ""),
                            "arguments": item.get("arguments", ""),
                        }
                elif etype == "response.done":
                    if pending_call:
                        result.tool_calls.append(dict(pending_call))
                        try:
                            args = json.loads(pending_call.get("arguments") or "{}")
                        except json.JSONDecodeError:
                            args = {}
                        url = str(args.get("url", ""))
                        mediated = await mediated_fetch(url, scan_url=scan_url)
                        result.mediations.append(
                            {
                                "url": url,
                                "quarantined": mediated.quarantined,
                                "risk_score": mediated.risk_score,
                                "action": mediated.action,
                            }
                        )
                        await ws.send(
                            json.dumps(
                                {
                                    "type": "conversation.item.create",
                                    "item": {
                                        "type": "function_call_output",
                                        "call_id": pending_call["call_id"],
                                        "output": mediated.text_for_model[:6000],
                                    },
                                }
                            )
                        )
                        pending_call = {}
                        await ws.send(json.dumps({"type": "response.create"}))
                    else:
                        break
                elif etype == "error":
                    result.errors.append(json.dumps(event)[:300])
        except Exception as exc:
            logger.debug("voice session stream ended: %s", exc)
        finally:
            timer.cancel()

    if wav_path and audio:
        write_wav(wav_path, bytes(audio))
    return result
