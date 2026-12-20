# Discord Sunflower Bot v0.1.1
The repository for Hamsteria's Discord Server Custom Personal Bot for Moderation and Management.

## Working on the bot

Run `python main.py` from the repository root so relative asset and database paths resolve.
Startup loads the environment and logging configuration, then loads each public
Python file in `cogs/` as a Discord extension. Add an `async def setup(bot)` function
to each new extension. Files beginning with an underscore are skipped.

| Location | Responsibility |
| --- | --- |
| `main.py` | Bot creation, intents, extension discovery and startup |
| `cogs/` | Commands and event listeners grouped by feature, including music, downloads, moderation, social links and welcome messages |
| `cogs/umamusume.py` | Guessing rounds, player commands and Discord replies |
| `uma/` | Scoring and answer matching, character queries, player storage and Discord views |
| `utils/` | Image processing, audio encoding, translation, logging and database configuration |
| `tests/` | Offline checks using a mocked Google client and temporary player databases |

The character catalog lives in `data/character_endpoint.db`. Player commands expect
`../bot_user_db/user_data.db` with the `user_stats` schema. Tests read only the
schema from the bundled `data/user_data.db`. The AFK command initializes the table
from `db_schemas/user_afk.sql` and replies, but does not yet store the status.

### Python style and checks

Use PEP 8 as the style guide. Ruff formats code with a 100-character line target,
sorts imports, and checks common errors. The settings are in `pyproject.toml`.
Keep Discord-specific commands in cogs and put independently testable rules and
storage operations in feature modules.

Run these from the project root with the project dependencies installed.
Ruff is an optional development tool.

```sh
python -m unittest discover -s tests -v
ruff check main.py cogs uma utils tests
ruff format --check main.py cogs uma utils tests
```

## SAY HELLO TO SUNFLOWER! 🌻
Sunflower is a Custom Bot
Currently it has minimal functionalities like
- deleting certain messages
- give you an image's Pixel Count(Non Transparent)
- say hello to you

The command for Sunflower is `s!`
when sunflower is online, it means it is currently running on my pc in the terminal
i am looking into transitioning this script to run in a raspberry pi 5 to increase its uptime

here are some of the commands you can try:
- `s!hello`
- `s!reply <your-message>`
- `s!pc` along with an image attachment or an image URL
- `s!cf` -> CoinFlip
- `s!random <lower bound[int]> <upper bound[int]>` -> Outputs a random number between <Lower bound> and <Upper Bound> both incl.
- `s!purge <# of messages you want to delete> -> Deletes # number of messages`

It also supports `{/}` commands!
Below are all the `{/}` commands which are available to use in this version.
- `/play <search_query or url>` -> only supports YT: To stream any yt video's Audio
- `/pause` : Pause the current song
- `/skip` : Skip the current playing song
- `/resume`: Resume the paused song
- `/clear`: Clear the queue and stop the currently playing media
- `/disconnect`: Disconnect bot from same voice channel as the invoker

### ChangeLog:
**v0.1.1**
- Added {/}`disconnect` which disconnects the bot from the Voice Channel.
- Renamed {/}`stop` to {/}`clear`, it does'nt disconnects from the channel anymore, instead just clears the queue and stops the current playing media.

[15/02/2026]
- Can now Selectively delete messages, messages reacted with ⭐ won't be deleted by standard 's!purge <count>' while 's!purgeall <count>' deletes everything
