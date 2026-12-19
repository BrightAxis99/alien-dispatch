# Alien Dispatch

*What the Humans Were Doing This Week.*

Each week the News Garden goes to a copy of alienGPT, and alienGPT's dispatch is published as a public web page.

## How it runs

1. Claude's Saturday scheduled task saves the week's News Garden as `gardens/YYYY-MM-DD.md`.
2. That starts the GitHub job in `.github/workflows/dispatch.yml`.
3. The job sends the Garden to OpenAI with alienGPT's own instructions (`prompts/aliengpt-instructions.md`) and the editorial instructions (`prompts/editorial-instructions.md`).
4. alienGPT's reply is saved in `dispatches/YYYY-MM-DD.md`.
5. The job builds the web pages in `docs/`. GitHub Pages serves them.
6. Claude copies the dispatch onto the "What the Humans Were Doing This Week" page and emails the links.

Claude never rewrites the dispatch.

## Settings

- Secret `OPENAI_API_KEY`: the OpenAI API key.
- Variable `OPENAI_MODEL` (optional): the OpenAI model. The default is `chat-latest`, the model ChatGPT uses.

## Changing alienGPT

Edit the two files in `prompts/`. The next run uses them.

## Running it by hand

Open the Actions tab, pick "Alien Dispatch", and press "Run workflow".
