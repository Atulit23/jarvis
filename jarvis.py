#!/usr/bin/env python3
import os
import sys
import json
import subprocess
import distro
import google.generativeai as genai
from plan_of_action_prompt import plan_of_action_prompt
from status_check_prompt import status_check_prompt

API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print(json.dumps({"output":[{"type":"reply_gen","content":"Missing GEMINI_API_KEY","reasoning":"env var not set"}]}))
    sys.exit(1)

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel(model_name="gemini-2.5-flash", system_instruction=plan_of_action_prompt)
status_model = genai.GenerativeModel(model_name="gemini-2.5-flash-lite", system_instruction=status_check_prompt)

current_dir = os.getcwd()
active_env = None
os_name = f"{distro.name()} {distro.version()} ({distro.id()})"

chat_file = "chats.json"
if os.path.exists(chat_file):
    with open(chat_file, "r") as f:
        chats = json.load(f)
else:
    chats = []

def build_context(chats_list):
    ctx = ""
    for c in chats_list:
        ctx += f"{c['role']}: {c['text']}\n"
    return ctx

def extract_json_from_text(text):
    text = text.strip().replace("```", "")
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no json found")
    sub = text[start:end+1]
    return json.loads(sub)

def safe_parse(text):
    try:
        return extract_json_from_text(text)
    except Exception:
        try:
            return json.loads(text)
        except Exception:
            return {"output":[{"type":"reply_gen","content": text, "reasoning":"model returned non-json; falling back to reply"}]}

def run_command_single(cmd):
    global current_dir, active_env
    if cmd.strip() == "":
        return ""
    
    if cmd.startswith("__CD__"):
        _, path = cmd.split(" ", 1)
        new_dir = os.path.abspath(os.path.join(current_dir, path.strip()))
        os.makedirs(new_dir, exist_ok=True)
        current_dir = new_dir
        return f"cwd -> {current_dir}"
    
    if cmd.startswith("__SOURCE__"):
        _, envpath = cmd.split(" ", 1)
        active_env = os.path.join(current_dir, envpath.strip()) if not os.path.isabs(envpath.strip()) else envpath.strip()
        return f"active_env -> {active_env}"
    
    wrapped = cmd
    if active_env:
        wrapped = f"source {active_env} && {cmd}"
        
    proc = subprocess.run(wrapped, shell=True, cwd=current_dir, capture_output=True, text=True, executable="/bin/bash")
    out = proc.stdout or ""
    err = proc.stderr or ""
    combined = (out + ("\n" + err if err else "")).strip()
    return combined

def run_heredoc(heredoc_text):
    global current_dir, active_env
    cmd = heredoc_text
    if active_env:
        cmd = f"source {active_env} && {cmd}"
    proc = subprocess.run(cmd, shell=True, cwd=current_dir, capture_output=True, text=True, executable="/bin/bash")
    out = proc.stdout or ""
    err = proc.stderr or ""
    combined = (out + ("\n" + err if err else "")).strip()
    return combined

question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
context = build_context(chats[-40:])
context += f"Use the following conversation history as memory.\n{context}"
context += f"My operating system is: {os_name}\n"
context += f"This is my current query: {question}. Only answer this."

resp = model.generate_content(context)

raw = resp.text or ""
parsed = safe_parse(raw)

actions = parsed.get("output", [])
overall_cmd_output = ""

for action in actions:
    t = action.get("type")
    
    if t == "reply_gen":
        continue
    
    if t == "file_writing":
        heredoc_cmd = "\n".join(action.get("content", []))
        out = run_heredoc(heredoc_cmd)
        overall_cmd_output = out
        continue
    
    if t == "command_exec":
        cmds = action.get("content", [])
        for cmd in cmds:
            if cmd.strip().startswith("__CD__") or cmd.strip().startswith("__SOURCE__"):
                out = run_command_single(cmd)
                overall_cmd_output = out
                continue
            if cmd.strip().startswith("cat << 'EOF'") or cmd.strip().startswith('cat << "EOF"') or ("\n" in cmd and "EOF" in cmd):
                out = run_heredoc(cmd)
            else:
                out = run_command_single(cmd)
            overall_cmd_output = out
            status_prompt = f"Previous message: {question}\nExecution output: {overall_cmd_output}\nAttempted commands: {cmds}\n"
            status_resp = status_model.generate_content(status_prompt)
            status_parsed = safe_parse(status_resp.text or "")
            
            if status_parsed.get("status") != "ok":
                new_cmds = status_parsed.get("content", [])
                new_file = status_parsed.get("file_content")
                if new_file:
                    heredoc_cmd = "\n".join(new_file)
                    run_heredoc(heredoc_cmd)
                for nc in new_cmds:
                    run_command_single(nc)

if not parsed.get("output"):
    parsed = {"output":[{"type":"reply_gen","content":"No actions returned by model","reasoning":"safety fallback"}]}

print(json.dumps(parsed))

chats.append({"text": question, "role": "atulit"})
chats.append({"text": raw, "role": "jarvis"})

if overall_cmd_output:
    chats.append({"text": f"Command output:\n{overall_cmd_output}", "role": "system"})
    
with open(chat_file, "w") as f:
    json.dump(chats, f, indent=2)
