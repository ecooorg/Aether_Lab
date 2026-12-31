"""Runs on a free Kaggle GPU, not here: an open model writes changes of the agent (`proposer.py`). No secrets, no
private data. It only writes text into replies.json; nothing the model wrote is run."""

import json
import os
import subprocess
import time
import urllib.request

SHA = "058c404e7abe9ef1fd94c2c5fd3822d5103f5a23"
REPO = "unsloth/Qwen3.8-27B-GGUF"
GOALS, SAMPLES, BUDGET = ("understanding", "growth", "initiative"), 2, 9000


def sh(command):
    subprocess.run(command, shell=True, check=True, cwd="/tmp")


def main():
    began = time.time()
    sh(f"git clone -q https://github.com/ecooorg/Aether_Lab.git lab && git -C lab checkout -q {SHA}")
    sh("git clone -q --depth 1 https://github.com/ggml-org/llama.cpp")
    drivers = subprocess.check_output("find /usr /opt -name 'libcuda.so*' 2>/dev/null | sort", shell=True, text=True)
    print("drivers:", drivers.split(), flush=True)  # the image keeps the driver where cmake does not look
    driver = f" -DCUDA_cuda_driver_LIBRARY={drivers.split()[0]}" if drivers.split() else ""
    sh("cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=ON -DBUILD_SHARED_LIBS=OFF -DLLAMA_CURL=OFF"
       + driver + " > cmake.log")
    sh("cmake --build llama.cpp/build -j 4 --target llama-server > build.log")
    from huggingface_hub import hf_hub_download, list_repo_files

    name = sorted(f for f in list_repo_files(REPO) if f.endswith("UD-Q4_K_M.gguf"))[0]
    path = hf_hub_download(REPO, name, local_dir="/tmp/model")
    log = open("/kaggle/working/server.log", "w")
    server = subprocess.Popen(["/tmp/llama.cpp/build/bin/llama-server", "-m", path, "-ngl", "99", "-c", "49152",
                               "-np", "1", "--jinja", "--port", "8080"], stdout=log, stderr=subprocess.STDOUT)
    for _ in range(300):
        time.sleep(3)
        if server.poll() is not None:
            raise SystemExit("the server stopped; see server.log")
        try:
            urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=5)
            break
        except OSError:
            pass
    os.chdir("/tmp/lab")
    from sys import path as places

    places.insert(0, "/tmp/lab")
    from island import proposer

    done = []
    for sample in range(SAMPLES):
        for goal in GOALS:
            if time.time() - began > BUDGET:
                break
            prompt = subprocess.check_output(["python", "-m", "island.proposer", "prompt", "--goal", goal], text=True)
            body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 20000, "temperature": 0.8,
                    "seed": 100 + sample, "cache_prompt": True,
                    # thinking off: the first run spent all 20000 tokens of every reply thinking and wrote no code
                    "chat_template_kwargs": {"enable_thinking": False}}
            request = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", json.dumps(body).encode(),
                                             {"Content-Type": "application/json"})
            start = time.time()
            try:
                told = json.load(urllib.request.urlopen(request, timeout=3600))
                message = told["choices"][0]["message"]
                code = proposer.extract(message.get("content") or "")
                one = {"goal": goal, "sample": sample, "code": code, "reply": message.get("content"),
                       "finish": told["choices"][0].get("finish_reason"), "usage": told.get("usage"),
                       "faults": proposer.check(code) if code else ["no code block"]}
            except OSError as fault:
                one = {"goal": goal, "sample": sample, "code": None, "faults": [repr(fault)]}
            one |= {"model": name, "commit": SHA, "seconds": round(time.time() - start)}
            done.append(one)
            print(goal, sample, one["seconds"], one.get("finish"), one["faults"], flush=True)
            with open("/kaggle/working/replies.json", "w") as out:
                json.dump(done, out, indent=1)
            if one.get("finish") == "length" and not code:  # cut off again: do not spend the hours on the rest
                server.kill()
                return
    server.kill()


main()
