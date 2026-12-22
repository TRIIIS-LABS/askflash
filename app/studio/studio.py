"""Askflash helper. Turns a described device into a program by running the
Claude Code or Codex that this Mac's owner has installed and signed in to.
It never sees, stores or forwards their login. Listens on this Mac only, until
the owner connects an iPhone (see Door)."""
import array, base64, hashlib, http.server, io, ipaddress, json, os, re, secrets, shutil, signal, socket, ssl, subprocess, sys
import tempfile, threading, time, urllib.parse, urllib.request, uuid, wave
from pathlib import Path
from PIL import Image
import bundle

here = Path(__file__).resolve().parent
private = Path.home() / "Library/Application Support/Askflash"
library = Path(os.environ.get("ASKFLASH_PROJECTS", Path.home() / "Askflash"))
PORT = int(os.environ.get("ASKFLASH_PORT", 19480))   # for the first start, after that studio.json has it
JOB_SECONDS = 30 * 60
lock = threading.RLock()
running = {}


def tool(name):
    return shutil.which(name) or next((str(p) for p in (Path.home() / ".local/bin" / name, Path("/opt/homebrew/bin") / name, Path("/usr/local/bin") / name, Path.home() / ".npm-global/bin" / name) if p.exists()), None)


def setting(name, default=None):
    """The owner's choices: claude_model, claude_profile and port in studio.json. See README.md."""
    return json.loads((private / "studio.json").read_text()).get(name) or default


def environment():
    """The owner's normal environment, without settings inherited from another agent session."""
    env = {k: v for k, v in os.environ.items()
           if k == "CLAUDE_CONFIG_DIR" or not k.startswith(("CLAUDE", "ANTHROPIC_", "CODEX_", "OPENAI_"))}
    # Which signed-in Claude profile to use, when it is not the default one.
    if profile := setting("claude_profile"): env["CLAUDE_CONFIG_DIR"] = os.path.expanduser(profile)
    return env


class Failure(Exception):
    pass


# Builders ------------------------------------------------------------------

SANDBOX = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                       "filesystem": {"denyRead": ["~/.ssh", "~/.aws", "~/.gnupg", "~/.codex", "~/.netrc", str(private)]}}}


def claude(folder, prompt, session):
    command = [tool("claude"), "-p", "--output-format", "stream-json", "--verbose",
               "--model", setting("claude_model", "claude-opus-5-6"), "--effort", "medium",
               "--append-system-prompt-file", str(here / "guide.md"),
               "--setting-sources", "project", "--strict-mcp-config", "--disable-slash-commands",
               "--settings", json.dumps(SANDBOX), "--permission-mode", "dontAsk",
               "--tools", "Read,Write,Edit,Glob,Grep,Bash,WebSearch,WebFetch",
               "--allowedTools", "Read(./**)", "Edit(./**)", "Glob", "Grep", "WebSearch", "WebFetch"]
    if session:
        command += ["--resume", session]
    return command, prompt


def codex(folder, prompt, session):
    options = ["--json", "--ignore-user-config", "--skip-git-repo-check", "-c", 'web_search="live"', "-c", 'approval_policy="never"']
    command = [tool("codex"), "exec", "-s", "workspace-write", "-C", str(folder)]
    command += ["resume", *options, session, "-"] if session else [*options, "-"]
    return command, prompt


def names(command):
    """Asset names from an `askflash art NAME "description" ...` command."""
    found = re.findall(r"""\b([A-Za-z][A-Za-z0-9_-]{0,22}):(?:\d+|full)\s+["']""", command)
    return ", ".join(n.replace("_", " ").replace("-", " ") for n in found[:3]) + (" and more" if len(found) > 3 else "") or "artwork"


def describe_command(text):
    if "askflash" in text and "--help" not in text:
        if re.search(r"askflash\S*\s+art\b", text): return "Painting " + names(text)
        if re.search(r"askflash\S*\s+fetch\b", text): return "Finding artwork"
        if re.search(r"askflash\S*\s+check\b", text): return "Trying it out"
        if re.search(r"askflash\S*\s+fit\b", text): return "Preparing artwork"
    if re.search(r"(>|-i ''|-i)\s*\S*main\.lua|main\.lua.{0,8}write", text): return "Writing the program"
    if re.search(r"\bart/|\bassets/", text) and re.search(r"python|sips|cat >", text): return "Drawing the artwork"
    return None


def describe_file(path):
    path = Path(path)
    if path.name == "main.lua": return "Writing the program"
    if path.suffix == ".svg": return "Drawing " + path.stem.replace("_", " ").replace("-", " ")
    if path.suffix == ".py": return "Preparing artwork"
    return None


def claude_event(e):
    """One stream-json line -> (step, session, final text, error)."""
    session = e.get("session_id")
    if e.get("type") == "result":
        if e.get("is_error") or e.get("subtype") != "success":
            return None, session, None, e.get("result") or "Claude stopped early."
        return None, session, e.get("result", ""), None
    step = None
    if e.get("type") == "assistant":
        for block in e["message"].get("content", []):
            if block.get("type") != "tool_use": continue
            name, given = block["name"], block.get("input", {})
            if name == "Bash": step = describe_command(given.get("command", ""))
            elif name in ("Write", "Edit"): step = describe_file(given.get("file_path", ""))
            elif name == "Read" and "preview" in given.get("file_path", ""): step = "Checking how it looks"
            elif name in ("WebSearch", "WebFetch"): step = "Looking things up"
    return step, session, None, None


def codex_event(e):
    kind = e.get("type", "")
    if kind == "thread.started": return None, e.get("thread_id"), None, None
    if kind in ("turn.failed", "error"):
        problem = e.get("error", e)
        return None, None, None, (problem.get("message") if isinstance(problem, dict) else str(problem)) or "Codex stopped early."
    item = e.get("item", {})
    what = item.get("type")
    if what == "agent_message" and kind == "item.completed": return None, None, item.get("text", ""), None
    if what == "command_execution": return describe_command(item.get("command", "")), None, None, None
    if what == "file_change":
        steps = [s for s in (describe_file(c.get("path", "")) for c in item.get("changes", [])) if s]
        return (steps[0] if steps else None), None, None, None
    if what == "web_search": return "Looking things up", None, None, None
    return None, None, None, None


BUILDERS = {"claude": (claude, claude_event), "codex": (codex, codex_event)}


# Artwork requests from inside the sandbox ------------------------------------

LOOK = ("Unless the description asks for another look, make it a flat vector illustration: a few big simple rounded shapes, solid saturated colors, "
        "at most three tones for each thing, black dot eyes on characters. No gradients, texture, outlines, gloss, glow or photorealism.")


def paint(prompt, target):
    if not tool("codex"):
        raise Failure("Painting is unavailable because Codex is not installed. Draw it as SVG instead.")
    with tempfile.TemporaryDirectory() as tmp:
        request = ("Use the built-in image generation tool exactly once to make the image described below, then copy the generated "
                   "file unchanged to ./out.png in the current folder and stop. Do not write code or edit the image.\n\n" + prompt)
        r = subprocess.run([tool("codex"), "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check", "-s", "workspace-write",
                            "-c", 'model_reasoning_effort="low"', "-c", 'approval_policy="never"', "-C", tmp, request],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=400, env=environment())
        out = Path(tmp) / "out.png"
        if not out.exists():
            print("paint:", r.stderr[-300:], file=sys.stderr)
            raise Failure("Painting did not work this time. Try once more or draw it as SVG.")
        with Image.open(out) as im: im.save(target)


def public(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.port not in (None, 443):
        raise Failure("Only https image addresses work.")
    for info in socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise Failure("That address is not on the public internet.")


class Careful(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        public(url)
        return super().redirect_request(req, fp, code, msg, headers, url)


def fetch(url, target):
    public(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (image fetch)"})
    with urllib.request.build_opener(Careful).open(req, timeout=30) as r:
        data = r.read((20 << 20) + 1)
    if len(data) > 20 << 20: raise Failure("That image is larger than 20 MB.")
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / ("in.svg" if b"<svg" in data[:2000] else "in")
        raw.write_bytes(data)
        try: im = bundle.picture(raw)
        except Exception: raise Failure("That address did not return an image.")
        im.thumbnail((2048, 2048))
        im.save(target)


def draw(text, path):
    """Render an SVG that may only refer to things inside itself."""
    if "<!ENTITY" in text or re.search(r"""href\s*=\s*["'](?!#|data:)|url\(\s*["']?(?!\s|#|data:|["'])|@import""", text):
        raise Failure("An SVG here cannot load other files. Put everything inside it.")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "in.svg"
        source.write_text(text)
        try: im = bundle.sips(source)
        except bundle.Problem as e: raise Failure(str(e))
        im.save(path.with_suffix(".tmp"), "PNG")
        path.with_suffix(".tmp").rename(path.with_suffix(".png"))


def work(folder, path):
    r = json.loads(path.read_text())
    if r["kind"] == "svg":
        draw(str(r["svg"]), path)
        return {}
    name = r["name"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,23}", name): raise Failure("Bad name.")
    (folder / "art").mkdir(exist_ok=True)
    target = folder / "art" / f"{name}.png"
    if r["kind"] == "art":
        style = ("Square full-bleed background scene that still works when cropped to a circle. No text, no frame."
                 if r.get("full") else "A single subject, centered and complete with nothing cropped, on a genuinely transparent background. No ground shadow, no text.")
        paint(f"{str(r['prompt'])[:1500]}\n\n{LOOK}\n\n{style}", target)
    else:
        fetch(str(r["url"]), target)
    return {"file": f"art/{name}.png"}


def serve_request(folder, path):
    try: reply = work(folder, path)
    except (Failure, subprocess.TimeoutExpired, OSError, ValueError, KeyError) as e:
        reply = {"error": str(e) if isinstance(e, Failure) else f"That did not work ({type(e).__name__}). Make it another way."}
    path.with_suffix(".reply").write_text(json.dumps(reply))
    path.with_suffix(".reply").rename(path.with_suffix(".done"))
    path.unlink(missing_ok=True)


# Projects --------------------------------------------------------------------

class Project:
    def __init__(self, folder):
        self.folder = folder
        self.info = json.loads((folder / "project.json").read_text())
        self.steps, self.status, self.error, self.process, self.stop, self.idea = [], "ready" if self.info["versions"] else "failed", "", None, False, ""

    @classmethod
    def create(cls):
        ident = time.strftime("%y%m%d-%H%M%S-") + secrets.token_hex(2)
        folder = library / ident
        (folder / "assets").mkdir(parents=True)
        (folder / "project.json").write_text(json.dumps({"id": ident, "name": "Being built", "sessions": {}, "versions": []}))
        return cls(folder)

    def keep(self):
        part = self.folder / "project.part"
        part.write_text(json.dumps(self.info, indent=1))
        part.rename(self.folder / "project.json")

    def view(self):
        return {"id": self.info["id"], "name": self.info["name"], "status": self.status, "error": self.error, "idea": self.idea,
                "steps": self.steps, "versions": self.info["versions"]}

    def step(self, text):
        again = {"Writing the program": "Improving it", "Trying it out": "Trying it again", "Checking how it looks": "Looking closer"}
        if text in again and text in self.steps: text = again[text]
        if text and (not self.steps or self.steps[-1] != text):
            self.steps.append(text)

    def prepare(self, base):
        """Lay out the workbench, and go back to an earlier version when asked."""
        f = self.folder
        launcher = f / "askflash"
        launcher.write_text(f"#!/bin/sh\nexec '{sys.executable}' '{here / 'askflash.py'}' \"$@\"\n")
        launcher.chmod(0o755)
        shutil.copy(here / "guide.md", f / "AGENTS.md")
        shutil.copy(here / "style.png", f)
        (f / "program.afb").unlink(missing_ok=True)
        shutil.rmtree(f / ".requests", ignore_errors=True)
        (f / ".requests").mkdir()
        if base:
            old = f / "versions" / str(base)
            shutil.copy(old / "main.lua", f / "main.lua")
            shutil.rmtree(f / "assets", ignore_errors=True)
            shutil.copytree(old / "assets", f / "assets")

    def build(self, idea, engine, base, spoken=False):
        try:
            self.prepare(base)
            with open(self.folder / "idea.md", "a") as out: out.write(f"- {idea}\n")
            session = self.info["sessions"].get(engine)
            first = not self.info["versions"]
            if first: prompt = f"Build this device: {idea}"
            else:
                prompt = f"Change this device: {idea}\n\nKeep everything else as it is, including saved values."
                if not session: prompt = "This folder already holds a finished device. Read idea.md and main.lua first.\n\n" + prompt
                else: prompt = f"The files are exactly version {base}, as saved. Any other edits you remember were undone, so read main.lua again.\n\n" + prompt
            if spoken: prompt = SPOKEN + prompt
            for attempt in range(3):
                final = self.run(engine, prompt)
                check = subprocess.run([sys.executable, str(here / "askflash.py"), "check"], cwd=self.folder, capture_output=True, text=True, timeout=240)
                if check.returncode == 0: break
                self.step("Fixing a problem")
                prompt = "./askflash check still fails:\n" + (check.stdout or check.stderr)[-1500:] + "\nFix it, then finish with the same kind of final message."
            else:
                raise Failure("It could not get this one working. Try describing it differently.")
            self.finish(idea, engine, final)
        except Failure as e:
            self.status, self.error = ("ready" if self.info["versions"] else "failed"), "" if self.stop else str(e)
        except Exception as e:
            print(f"build {self.info['id']}: {e!r}", file=sys.stderr)
            self.status, self.error = ("ready" if self.info["versions"] else "failed"), "Something went wrong in the helper on your Mac."
        finally:
            with lock: running.pop(self.info["id"], None)

    def run(self, engine, prompt):
        make, read = BUILDERS[engine]
        command, stdin = make(self.folder, prompt, self.info["sessions"].get(engine))
        log = open(self.folder / "build.log", "a")
        self.process = p = subprocess.Popen(command, cwd=self.folder, env=environment(), text=True, start_new_session=True,
                                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        p.stdin.write(stdin); p.stdin.close()
        timer = threading.Timer(JOB_SECONDS, self.kill)
        timer.start()
        threading.Thread(target=self.answer, args=(p,), daemon=True).start()
        final = problem = None
        try:
            for line in p.stdout:
                log.write(line); log.flush()
                try: event = json.loads(line)
                except ValueError: continue
                step, session, text, error = read(event)
                self.step(step)
                if session: self.info["sessions"][engine] = session; self.keep()
                final, problem = text if text is not None else final, error or problem
            p.wait()
        finally:
            timer.cancel(); log.close(); self.process = None
        if self.stop: raise Failure("Stopped.")
        if final is None or (p.returncode and problem):
            raise Failure(problem or f"{engine.title()} stopped before finishing. Open it on this Mac to check that you are signed in.")
        return final

    def answer(self, process):
        while process.poll() is None:
            for path in list((self.folder / ".requests").glob("*.json")):
                taken = path.rename(path.with_suffix(".taken"))
                threading.Thread(target=serve_request, args=(self.folder, taken), daemon=True).start()
            time.sleep(.25)

    def finish(self, idea, engine, final):
        lines = [l.strip(" #*") for l in final.strip().splitlines() if l.strip()]
        name = lines[0].rstrip(".") if lines and len(lines[0]) <= 40 else self.info["name"]
        n = len(self.info["versions"]) + 1
        to = self.folder / "versions" / str(n)
        to.mkdir(parents=True)
        shutil.copy(self.folder / "main.lua", to)
        shutil.copy(self.folder / "program.afb", to)
        shutil.copy(self.folder / "preview.png", to)
        shutil.copy(self.folder / "icon.png", to)
        shutil.copytree(self.folder / "assets", to / "assets")
        self.info["name"] = name
        self.info["versions"].append({"n": n, "idea": idea, "engine": engine, "about": " ".join(lines[1:])[:400]})
        self.keep()
        self.status, self.error = "ready", ""

    def kill(self):
        p = self.process
        if p and p.poll() is None:
            try: os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError: pass


projects = {}


def start(idea, engine, project=None, base=0, spoken=False):
    idea = " ".join(str(idea).split())
    if not 1 <= len(idea) <= 2000: raise Failure("Describe the device in up to 2,000 characters.")
    if engine not in BUILDERS or not tool(engine): raise Failure(f"{engine.title()} is not installed on this Mac.")
    with lock:
        if running: raise Failure("Something else is being built right now.")
        if project is None:
            project = Project.create()
            projects[project.info["id"]] = project
        elif not 1 <= base <= len(project.info["versions"]): base = len(project.info["versions"])
        running[project.info["id"]] = project
        project.steps, project.status, project.error, project.stop, project.idea = ["Thinking it through"], "building", "", False, idea
    threading.Thread(target=project.build, args=(idea, engine, base, spoken), daemon=True).start()
    return project.view()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args): pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data))); self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 <= size <= 20000: raise Failure("That is too long.")
        body = json.loads(self.rfile.read(size) or b"{}")
        if not isinstance(body, dict): raise ValueError
        return body

    def handle_request(self):
        try:
            if not self.server.token or not secrets.compare_digest(self.headers.get("Authorization", "").encode(), b"Bearer " + self.server.token.encode()):
                return self.reply(401, {"error": "Not paired with this Mac."})
            if self.server is door.server: door.seen = time.time()
            parts = [p for p in self.path.split("?")[0].split("/") if p]
            if self.command == "POST" and parts[-1:] == ["listen"]:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 1_200_000: raise Failure("That recording is too long.")
                return self.reply(200, {"text": hear(self.rfile.read(size), projects.get(parts[1]) if len(parts) == 3 else None)})
            body = self.body() if self.command == "POST" else {}
            if parts and parts[0] == "phone" and self.server is not door.server: return self.reply(200, door.answer(self.command, parts[1:]))
            if parts == ["status"]: return self.reply(200, {"engines": [e for e in BUILDERS if tool(e)], "building": list(running)})
            if parts == ["projects"]:
                if self.command == "POST": return self.reply(200, start(body.get("idea", ""), body.get("engine", "claude"), spoken=bool(body.get("spoken"))))
                return self.reply(200, [p.view() for _, p in sorted(projects.items(), reverse=True) if p.info["versions"] or p.status == "building"])
            project = projects.get(parts[1]) if len(parts) > 1 and parts[0] == "projects" else None
            if not project: return self.reply(404, {"error": "That device is not on this Mac."})
            rest = parts[2:]
            if self.command == "GET" and not rest: return self.reply(200, project.view())
            if self.command == "GET" and len(rest) == 1 and rest[0].isdigit():
                return self.reply(200, (project.folder / "versions" / rest[0] / "program.afb").read_bytes(), "application/octet-stream")
            if self.command == "GET" and len(rest) == 2 and rest[0].isdigit() and rest[1] == "source":
                return self.reply(200, (project.folder / "versions" / rest[0] / "main.lua").read_bytes(), "text/plain")
            if self.command == "GET" and len(rest) == 2 and rest[0].isdigit() and rest[1] == "icon":
                return self.reply(200, (project.folder / "versions" / rest[0] / "icon.png").read_bytes(), "image/png")
            if self.command == "POST" and rest == ["change"]: return self.reply(200, start(body.get("idea", ""), body.get("engine", "claude"), project, int(body.get("base", 0)), bool(body.get("spoken"))))
            if self.command == "POST" and rest == ["stop"]:
                project.stop = True; project.kill()
                return self.reply(200, project.view())
            self.reply(404, {"error": "Not found."})
        except Failure as e: self.reply(400, {"error": str(e)})
        except FileNotFoundError: self.reply(404, {"error": "Not found."})
        except (ValueError, TypeError): self.reply(400, {"error": "Bad request."})

    do_GET = do_POST = handle_request


# Voice -----------------------------------------------------------------------

SPOKEN = "These words were spoken and turned into text, so a word may be misheard. Read them the way that makes sense for this device.\n\n"


def hear(sound, project=None):
    """The words in a WAV recording from the phone. ElevenLabs when there is a key for it, else this Mac."""
    try:
        with wave.open(io.BytesIO(sound)) as w:
            if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (16000, 1, 2): raise Failure("That recording can't be read.")
            pcm = w.readframes(16000 * 30)
    except (wave.Error, EOFError): raise Failure("That recording can't be read.")
    samples = array.array("h", pcm[:len(pcm) // 2 * 2])
    if len(samples) < 16000 * .4: raise Failure("Keep holding while you talk.")
    if max(max(samples), -min(samples)) < 250: raise Failure("I couldn't hear anything. Try again.")
    words = None
    if (private / "elevenlabs.key").exists():
        try: words = scribe(pcm)
        except (OSError, ValueError, KeyError, TypeError) as e:   # never the key: urllib errors only hold the reply
            print(f"ElevenLabs did not answer ({getattr(e, 'code', type(e).__name__)}), using this Mac", file=sys.stderr, flush=True)
    if words is None: words = whisper(sound, project)
    # Sounds can come back as notes, such as [BLANK_AUDIO] or (wind blowing).
    words = " ".join(re.sub(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*", " ", words).split())
    if not re.search(r"\w", words): raise Failure("I couldn't hear any words. Try again.")
    return words


def scribe(pcm):
    """ElevenLabs gets the recording and nothing else."""
    edge = uuid.uuid4().hex
    fields = {"model_id": "scribe_v3", "file_format": "pcm_s16le_16", "language_code": "en", "no_verbatim": "true", "tag_audio_events": "false", "timestamps_granularity": "none"}
    form = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items())
    form += f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="voice.pcm"\r\nContent-Type: application/octet-stream\r\n\r\n'
    request = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", form.encode() + pcm + f"\r\n--{edge}--\r\n".encode(),
                                     {"xi-api-key": (private / "elevenlabs.key").read_text().strip(), "Content-Type": f"multipart/form-data; boundary={edge}"})
    with urllib.request.urlopen(request, timeout=12) as r: return json.loads(r.read())["text"]


def whisper(sound, project=None):
    models = Path.home() / ".cache/whisper-cpp"
    model = next((m for m in (models / "ggml-large-v3-turbo-q5_0.bin", models / "ggml-small.en.bin") if m.exists()), None)
    if not tool("whisper-cli") or not model: raise Failure("Speech recognition is not available right now.")
    # The hint sounds like something said just before, which helps with accents. It is only safe behind the
    # voice detector: given plain noise, the recogniser repeats the hint.
    voice, extra = models / "ggml-silero-v5.1.2.bin", []
    if voice.exists():
        name = project.info["name"] if project and project.info["versions"] else "Make me a device"
        extra = ["--vad", "-vm", str(voice), "--prompt", f"{name}. Make it bigger. Change the colour."]
    with tempfile.TemporaryDirectory(dir=private) as t:
        path = Path(t, "voice.wav"); path.write_bytes(sound)
        done = subprocess.run([tool("whisper-cli"), "-m", str(model), "-f", str(path), "-l", "en", "-nt", "-np", *extra],
                              capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    return "" if done.returncode else done.stdout


# iPhone ----------------------------------------------------------------------

class Door:
    """The way in for the owner's iPhone. It stays shut until "Connect iPhone" is opened on this
    Mac. The code on screen holds this Mac's certificate fingerprint and a password that works once,
    so the phone knows it reached this Mac and filming the code gives nothing away afterwards."""
    def __init__(self):
        self.file, self.pem, self.server, self.code, self.until, self.tries, self.seen = private / "phone.json", private / "phone.pem", None, None, 0, 0, 0

    def open(self):
        if self.server: return
        if not self.pem.exists():
            part = self.pem.with_suffix(".part")
            with tempfile.TemporaryDirectory(dir=private) as t:   # readable by this user only
                subprocess.run(["/usr/bin/openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650", "-subj", "/CN=Askflash", "-keyout", f"{t}/key", "-out", f"{t}/seal"],
                               capture_output=True, check=True, timeout=60)
                with open(part, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
                    f.write(Path(t, "key").read_text() + Path(t, "seal").read_text())
            part.rename(self.pem)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(self.pem)
        server = DoorServer(("0.0.0.0", setting("port", PORT) + 1), Knock)
        server.context, server.token = context, json.loads(self.file.read_text())["token"] if self.file.exists() else None
        self.server = server
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def answer(self, command, rest):
        """Requests from this Mac: show a new code, see whether it was used, or disconnect."""
        with lock:
            if command == "POST" and rest == ["off"]:
                self.file.unlink(missing_ok=True); self.code = None
                if self.server: self.server.shutdown(); self.server.server_close(); self.server = None
            elif command == "POST":
                self.open()
                self.code, self.until, self.tries = secrets.token_urlsafe(16), time.time() + 600, 0
                der = ssl.PEM_cert_to_DER_cert(self.pem.read_text()[self.pem.read_text().index("-----BEGIN CERTIFICATE"):])
                seal = base64.urlsafe_b64encode(hashlib.sha256(der).digest()).decode().rstrip("=")
                name = subprocess.run(["/usr/sbin/scutil", "--get", "LocalHostName"], capture_output=True, text=True, timeout=10).stdout.strip()
                return {"link": f"askflash://connect?h={name}.local&p={setting('port', PORT) + 1}&f={seal}&c={self.code}"}
            return {"waiting": bool(self.code) and time.time() < self.until, "connected": bool(self.server and self.server.token), "seen": round(time.time() - self.seen) if self.seen else None}

    def welcome(self, code):
        """The phone swaps the one-time code for its own key, and learns the display's key with it."""
        with lock:
            if not self.code or time.time() > self.until or self.tries >= 5: raise Failure("That code has expired. Open Connect iPhone on your Mac again.")
            self.tries += 1
            if not secrets.compare_digest(str(code).encode(), self.code.encode()): raise Failure("That code did not work. Open Connect iPhone on your Mac again.")
            token, self.code = secrets.token_hex(32), None
            part = self.file.with_suffix(".part")
            with open(part, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as f: json.dump({"token": token}, f)
            part.rename(self.file)
            self.server.token = token
            display = private / "pair.json"
            return {"token": token, "display": json.loads(display.read_text()) if display.exists() else None}


class DoorServer(http.server.ThreadingHTTPServer):
    def get_request(self):
        connection, address = super().get_request()
        # The handshake happens in the visitor's own thread, so a slow one holds nobody up.
        return self.context.wrap_socket(connection, server_side=True, do_handshake_on_connect=False), address

    def verify_request(self, request, address): return ipaddress.ip_address(address[0]).is_private
    def handle_error(self, request, address): pass


class Knock(Handler):
    timeout = 20

    def do_POST(self):
        if self.path != "/connect": return self.handle_request()
        try: self.reply(200, door.welcome(self.body().get("code", "")))
        except Failure as e: self.reply(400, {"error": str(e)})
        except (ValueError, TypeError): self.reply(400, {"error": "Bad request."})


door = Door()


def main():
    library.mkdir(exist_ok=True)
    private.mkdir(mode=0o700, parents=True, exist_ok=True)
    access = private / "studio.json"
    if not access.exists():
        with open(access, "x", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            json.dump({"port": PORT, "token": secrets.token_hex(32)}, f)
    settings = json.loads(access.read_text())
    for folder in library.iterdir():
        if (folder / "project.json").exists():
            projects[folder.name] = Project(folder)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", settings["port"]), Handler)
    server.token = settings["token"]
    if door.file.exists(): door.open()
    # Builds and the phone both need this Mac awake. The screen may still turn off.
    subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    # Quitting the app, or closing a terminal window, ends a running build properly too.
    def leave(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave); signal.signal(signal.SIGHUP, leave)
    print(f"Askflash helper is ready. Builders: {', '.join(e for e in BUILDERS if tool(e)) or 'none found'}. Devices are kept in {library}.", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        for p in list(running.values()): p.stop = True; p.kill()


if __name__ == "__main__":
    main()
