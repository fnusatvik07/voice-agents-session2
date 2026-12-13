# Voice Agents · Session 2 — one-word commands for everything.
#
#   make            show this list
#   make start      bring the whole phone line up in the background (dashboard + agent + ngrok)
#   make status     what is running, and is every connection green?
#   make stop       stop everything
#   make show       class mode: narrated log of the phone agent in THIS terminal (dashboard + ngrok in the background)
#
# Background processes write their output to logs/ and their process ids to .run/.
# Change the public address with:  make start NGROK_HOST=your-name.ngrok-free.dev

NGROK_HOST ?= rasping-fading-depose.ngrok-free.dev
AGENT_PORT ?= 7860
DASH_PORT  ?= 8091
# RECORD=1 records phone calls with Twilio (for the promo video)
RECORD     ?= 0

UV    := uv run
LOGS  := logs
RUN   := .run

# links that live on claude.ai (open them in the browser)
DECK_URL    := https://claude.ai/artifact/ScoVigYehMn3WMVgFUkmWg
JOURNEY_URL := https://claude.ai/artifact/FDKc2zXLqYGNrmXJg4SsCe

.DEFAULT_GOAL := help
.PHONY: help setup keys seed dashboard agent phone ngrok start start-web stop status logs test eval \
        show show-web notebooks diagrams journey open

help:  ## show this list
	@awk 'BEGIN {FS = ":.*## "} /^[a-z-]+:.*## / {printf "  \033[1mmake %-11s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# ---------------------------------------------------------------- 1. set up
setup:  ## install everything (Python 3.11-3.13, uv)
	uv sync
	@test -f .env || (cp .env.example .env && echo "created .env: add your keys")

keys:  ## which API keys are set in .env (yes/no only, never the values)
	@$(UV) python -c "from dotenv import dotenv_values as d; e=d('.env'); \
	[print(f'  {k:22} {\"yes\" if e.get(k) else \"--\"}') for k in ['OPENAI_API_KEY','ASSEMBLYAI_API_KEY','DEEPGRAM_API_KEY','CARTESIA_API_KEY','TWILIO_ACCOUNT_SID','TWILIO_AUTH_TOKEN','TWILIO_PHONE_NUMBER','HUMAN_AGENT_NUMBER']]"

seed:  ## reset the store database (fresh orders, no returns, no calls; dates move to today)
	$(UV) python store/seed.py

# ---------------------------------------------------------------- 2. run one piece in the foreground (Ctrl+C stops it)
dashboard:  ## the live dashboard on http://localhost:8091
	DASHBOARD_PORT=$(DASH_PORT) $(UV) dashboard/server.py

agent:  ## the agent in the BROWSER: open http://localhost:7860/client
	$(UV) bots/acme_agent.py --port $(AGENT_PORT)

phone:  ## the agent on the PHONE line (needs ngrok running: make ngrok)
	RECORD_CALLS=$(RECORD) $(UV) bots/acme_agent.py -t twilio -x $(NGROK_HOST) --port $(AGENT_PORT)

ngrok:  ## the public address Twilio calls (keep this running)
	ngrok http --url=$(NGROK_HOST) $(AGENT_PORT)

# ---------------------------------------------------------------- 3. everything in the background
start: stop  ## start dashboard + phone agent + ngrok in the background
	@mkdir -p $(LOGS) $(RUN)
	@DASHBOARD_PORT=$(DASH_PORT) nohup $(UV) dashboard/server.py > $(LOGS)/dashboard.log 2>&1 & echo $$! > $(RUN)/dashboard.pid
	@RECORD_CALLS=$(RECORD) nohup $(UV) bots/acme_agent.py -t twilio -x $(NGROK_HOST) --port $(AGENT_PORT) > $(LOGS)/agent.log 2>&1 & echo $$! > $(RUN)/agent.pid
	@nohup ngrok http --url=$(NGROK_HOST) $(AGENT_PORT) --log=stdout > $(LOGS)/ngrok.log 2>&1 & echo $$! > $(RUN)/ngrok.pid
	@echo "starting… (about 10 seconds)"; sleep 10; $(MAKE) --no-print-directory status

start-web: stop  ## start dashboard + BROWSER agent in the background (no phone, no ngrok)
	@mkdir -p $(LOGS) $(RUN)
	@DASHBOARD_PORT=$(DASH_PORT) nohup $(UV) dashboard/server.py > $(LOGS)/dashboard.log 2>&1 & echo $$! > $(RUN)/dashboard.pid
	@nohup $(UV) bots/acme_agent.py --port $(AGENT_PORT) > $(LOGS)/agent.log 2>&1 & echo $$! > $(RUN)/agent.pid
	@echo "starting… (about 10 seconds)"; sleep 10
	@echo "  talk to it:  http://localhost:$(AGENT_PORT)/client"; echo "  dashboard:   http://localhost:$(DASH_PORT)"

show: stop  ## class mode: dashboard + ngrok in the background, the PHONE agent here with a narrated log
	@mkdir -p $(LOGS) $(RUN)
	@DASHBOARD_PORT=$(DASH_PORT) nohup $(UV) dashboard/server.py > $(LOGS)/dashboard.log 2>&1 & echo $$! > $(RUN)/dashboard.pid
	@nohup ngrok http --url=$(NGROK_HOST) $(AGENT_PORT) --log=stdout > $(LOGS)/ngrok.log 2>&1 & echo $$! > $(RUN)/ngrok.pid
	@sleep 3; echo "dashboard http://localhost:$(DASH_PORT) and ngrok are running in the background. Ctrl+C stops only the agent."
	CLASS_LOG=1 RECORD_CALLS=$(RECORD) $(UV) bots/acme_agent.py -t twilio -x $(NGROK_HOST) --port $(AGENT_PORT)

show-web: stop  ## class mode for the BROWSER agent (no ngrok): narrated log here, dashboard in the background
	@mkdir -p $(LOGS) $(RUN)
	@DASHBOARD_PORT=$(DASH_PORT) nohup $(UV) dashboard/server.py > $(LOGS)/dashboard.log 2>&1 & echo $$! > $(RUN)/dashboard.pid
	@sleep 3; echo "dashboard http://localhost:$(DASH_PORT)   talk to it: http://localhost:$(AGENT_PORT)/client"
	CLASS_LOG=1 $(UV) bots/acme_agent.py --port $(AGENT_PORT)

stop:  ## stop everything started by make (and any leftover agent/dashboard/ngrok)
	@for p in $(RUN)/*.pid; do [ -f "$$p" ] && kill $$(cat "$$p") 2>/dev/null; rm -f "$$p"; done; true
	@pkill -f "bots/acme_agent.py" 2>/dev/null; pkill -f "dashboard/server.py" 2>/dev/null; \
	 pkill -f "ngrok http --url=$(NGROK_HOST)" 2>/dev/null; sleep 1; echo "stopped"

status:  ## is each piece up, and are the connections green?
	@printf "  dashboard  :$(DASH_PORT)   "; lsof -iTCP:$(DASH_PORT) -sTCP:LISTEN >/dev/null 2>&1 && echo up || echo DOWN
	@printf "  agent      :$(AGENT_PORT)   "; lsof -iTCP:$(AGENT_PORT) -sTCP:LISTEN >/dev/null 2>&1 && echo up || echo DOWN
	@printf "  ngrok              "; curl -s -m 2 http://127.0.0.1:4040/api/tunnels >/dev/null && echo "up -> https://$(NGROK_HOST)" || echo DOWN
	@curl -s -m 8 http://localhost:$(DASH_PORT)/api/health 2>/dev/null | $(UV) python -c "import json,sys; \
	[print(f'  {\"ok \" if r[\"status\"]==\"ok\" else \"!! \"} {r[\"label\"]:22} {r[\"detail\"][:70]}') for r in json.load(sys.stdin)['checks']]" 2>/dev/null || true

logs:  ## follow the agent's log (Ctrl+C to stop following)
	@tail -n 40 -f $(LOGS)/agent.log

# ---------------------------------------------------------------- 4. check it
test:  ## 6 typed-conversation checks through the real flow and tools (needs OPENAI_API_KEY)
	$(UV) python tests/test_acme_text.py

eval:  ## 17 scripted callers scored by an AI judge -> tests/eval_results.md (a few cents)
	$(UV) python tests/conversation_eval.py

# ---------------------------------------------------------------- 5. rebuild the class materials
diagrams:  ## redraw the concept diagrams (assets/diagrams/*.svg)
	$(UV) python scripts/diagrams.py

notebooks:  ## rebuild and run the six notebooks (calls the AI services)
	$(UV) python scripts/build_notebooks.py --execute

journey:  ## rebuild the Call Journey page (line numbers re-read from the code)
	python3 scripts/walkthrough/build.py

open:  ## open the dashboard, the Call Journey page and the deck in the browser
	@open http://localhost:$(DASH_PORT); open $(JOURNEY_URL); open $(DECK_URL)
