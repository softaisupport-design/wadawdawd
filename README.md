# Chaos + Game Discord Bot

This project creates a Python Discord bot that combines:

- Chaos bot features: random events, fake system messages, and unexpected command warnings
- Game bot features: XP, coins, daily rewards, work, rob, gamble, quests, achievements, shop, and leaderboard

## Commands

- `!profile`
- `!daily`
- `!work`
- `!rob @user`
- `!gamble <amount>`
- `!leaderboard`
- `!event`
- `!achievement`
- `!shop`
- `!buy <item>`
- `!help`

## Setup

1. Create a virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your Discord bot token.
4. Run the bot:
   ```bash
   python bot.py
   ```

## Notes

- The bot stores user data in `data/users.json`.
- Random chaos messages appear occasionally on normal chat messages.
- Unknown `!` commands trigger fake system warnings to mimic the chaos bot behavior.
"# lolollllllllllll" 
