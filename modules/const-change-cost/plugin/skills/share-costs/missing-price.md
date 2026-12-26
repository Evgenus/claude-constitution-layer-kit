# Find and save a missing price

These are the details of step 7 of the skill `share-costs`. They are for a Claude model that neither the
pinned ccusage nor this plugin's own list has a price for.

1. Open the official price page, https://platform.claude.com/docs/en/about-claude/pricing, with a tool that
   reads the web. Take the price from that page alone. Never take it from memory, from another site or from
   another model's row.
2. Where the page does not list the model, or you cannot open it, stop here. Tell the person, and share the
   cost with "about" or "at least" as the report shows it. A local model has no price there either.
3. Write the price in the project's `constitution.yaml`, under the model's name, as the
   line at session start or the report shows it:

   ```yaml
   const-change-cost:
     pricing_overrides:
       claude-example-9-1:
         inputCostPerToken: 0.000004             # the page: $4 / MTok
         outputCostPerToken: 0.00002             # the page: $20 / MTok
         cacheCreationInputTokenCost: 0.000005   # the page, 5m cache writes: $5 / MTok
         cacheReadInputTokenCost: 0.0000002      # the page, cache hits: $0.20 / MTok
   ```

   Each number is the page's, divided by 1,000,000. These numbers are an example: use the page's. Add
   `fastMultiplier` where the page has a fast mode price for the model: the fast input price divided by the
   plain one, such as `2`. Where the page gives two prices by the length of the prompt, take the first and tell
   the person. Where the block or the key is there already, add to it.
4. Check: multiply each number by 1,000,000 and compare it with the page again. One zero too many makes the
   cost ten times wrong, and nothing else catches it. Show the person the model and its prices.
5. Where the project has no `constitution.yaml`, ask the person before you make one. It then needs a first
   line `module_prefix: const-`.
6. Count again with the command `count-costs.sh --all`, which step 6 of the skill gives with its path. Each
   commit that lacked the price is counted again, while its transcript stands. A line `BROKEN:` says what is
   wrong with the setting: mend it and count again. Where the command is refused, say that a later pass counts
   it. Then make the block or the trailers again. Where a cost still reads "about" or "at least" after
   that, look at the models the report names. Another model of the commit may have no official price. Where it
   is the model whose price you saved, the commit was not counted again. Its transcript may be gone or changed,
   or another pass may hold the lock. Share the cost as the report shows it, and give no reason you did not see.
7. Commit the setting as the project commits its other changes. It reaches another branch by a merge.
