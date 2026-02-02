---
name: weekly-digest
description: Generate a weekly digest of posts from 80+ top tech blogs. Fetches RSS feeds, filters by week, and creates summaries.
---

# Weekly RSS Digest

Generate a scannable summary of this week's posts from the most popular tech blogs.

## Workflow

1. **Fetch posts** - Run the fetch script to get this week's posts:
   ```bash
   uv run $SKILL_DIR/fetch.py
   ```

   For last week's posts:
   ```bash
   uv run $SKILL_DIR/fetch.py --week last
   ```

   For a specific week:
   ```bash
   uv run $SKILL_DIR/fetch.py --week 2024-W05
   ```

2. **Review the output** - The script returns JSON with all posts from the target week.

3. **Generate summaries** - For each post, write a concise one-line summary based on the title and excerpt. Focus on what makes the post interesting or useful.

4. **Write the digest** - Create a markdown file at `notes/digests/{week_label}-digest.md` with this format:

   ```markdown
   # Weekly Digest: {week_label}

   {post_count} posts from {blog_count} blogs

   ## {blog_name}

   - **[{title}]({link})** - {one-line summary}

   ## {next_blog_name}

   ...
   ```

   Group posts alphabetically by blog name.

5. **Report results** - Tell the user how many posts were found and where the digest was saved.

## Tips

- If a post's excerpt is empty or unclear, summarize based on the title alone
- Keep summaries to one sentence, focusing on the key insight or topic
- Skip posts that appear to be duplicates or non-content (e.g., "Comments on...")
