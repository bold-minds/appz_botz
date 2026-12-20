# Copyright 2026 Bold Minds
"""appz's tools, which any of its skills may run.

checks.py contains the code the skills' checks share: reading their inputs, and the rules that work the same way in
every skill. make_whiteboard.py lays out a design as the whiteboard the owner comments on. bot.py and
pull_request.py work on GitHub as the bot, a GitHub App, and github.py contains what they share. app_repo.py makes an
app's repository and its board as the owner, with the rules in ruleset.json, and publish_tasks.py puts an approved
milestone's tasks on it as issues, as the bot.
"""
