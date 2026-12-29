# Get It?

Get It? is a learning-by-teaching website. Students explain a topic to a persistent AI bot using text or drawings, then see how the bot performs on a 50-mark knowledge check. The aim is to make gaps in an explanation visible while there is still time to revisit them.

## How it works

1. Name your bot and choose a subject, study level, topic and teaching time.
2. Teach through the chat or drawing pad. The bot's topic notebook and visual graph retain the ideas you share.
3. Review the knowledge check and revisit a topic to build on earlier teaching.
4. Open the learning library for compact revision notes and diagrams generated from your taught ideas.

## Built with

The website uses HTML, CSS, JavaScript and Three.js. A Python FastAPI server coordinates Gemini's structured responses, while SQLite stores topic memories, graph connections, lesson history and leaderboard results. Browser profiles are local to the device.

## Running and verification

See [README.md](README.md) for the clickable start and stop files, Gemini configuration and test commands. Automated tests use isolated databases and mocked model responses. Live Gemini requests require an API key and may incur charges.
