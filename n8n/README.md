# n8n: Webhook + Telegram + Slack
Import `documind_webhook_workflow.json` for a working webhook -> FastAPI -> JSON response flow. Configure n8n credentials in your own instance; never export bot tokens.

## Telegram branch
Add Telegram Trigger (message), HTTP Request POST to `http://host.docker.internal:8000/webhooks/n8n` with JSON `={{ { question: $json.message.text } }}`, then Telegram Send Message using originating chat ID and the HTTP response `answer`. Configure bot token credentials in n8n.

## Slack branch
Add Slack Trigger (message event), HTTP Request POST to the same API with `question` from message text, then Slack Send Message to the originating channel with the returned `answer`. Configure OAuth credentials, bot scopes and event subscriptions in Slack.

For n8n not running in Docker, replace host.docker.internal with a reachable backend hostname/IP.
