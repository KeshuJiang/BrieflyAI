import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import click

from .config import load_config
from .scrapers import ALL_SCRAPERS, make_kol_scraper
from .briefing_generator import generate_briefing
from .emailer import render_email, send_briefing

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def scrape_all(config: dict, max_items: int) -> dict[str, list[dict]]:
    """Run all enabled scrapers in parallel."""
    sources = config.get("sources", {})
    enabled = {name: fn for name, fn in ALL_SCRAPERS.items() if sources.get(name, True)}

    # KOL tracker is config-driven — add it dynamically when enabled
    if sources.get("kol_updates", True):
        kols = config.get("kols", [])
        if kols:
            enabled["kol_updates"] = make_kol_scraper(kols)

    results = {}
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {
            executor.submit(fn, max_items): name
            for name, fn in enabled.items()
        }
        for future in as_completed(futures):
            name = futures[future]
            try:
                data = future.result()
                results[name] = data
                logger.info("Scraped %d items from %s", len(data), name)
            except Exception:
                logger.exception("Failed to scrape %s", name)
                results[name] = []

    return results


@click.command()
@click.option("--mode", type=click.Choice(["daily", "weekly"]), default="daily", help="Briefing mode")
@click.option("--config", "config_path", default=None, help="Path to config.yaml")
@click.option("--dry-run", is_flag=True, help="Generate briefing but don't send email")
@click.option("--output", "output_path", default=None, help="Save briefing to file")
@click.option("--debug", is_flag=True, help="Render email HTML to brieflyai_debug.html for IDE inspection (no email sent)")
def cli(mode: str, config_path: str | None, dry_run: bool, output_path: str | None, debug: bool):
    """BrieflyAI - GenAI Intelligence Briefings delivered to your inbox."""
    config = load_config(config_path)
    briefing_config = config.get("briefing", {})
    max_items = briefing_config.get(f"{mode}_max_items_per_source", 10)

    logger.info("Starting %s briefing generation...", mode)

    # Step 1: Scrape all sources
    logger.info("Scraping data sources...")
    scraped_data = scrape_all(config, max_items)

    total = sum(len(v) for v in scraped_data.values())
    if total == 0:
        logger.warning("No data scraped from any source. Aborting.")
        return

    logger.info("Total items scraped: %d", total)

    # Step 2: Generate briefing via Bedrock
    logger.info("Generating briefing with AWS Bedrock...")
    briefing = generate_briefing(scraped_data, mode, config)

    # Step 3: Output / send
    if output_path:
        with open(output_path, "w") as f:
            f.write(briefing)
        logger.info("Briefing saved to %s", output_path)

    if debug:
        _, html_content, _ = render_email(briefing, mode)
        debug_path = Path("brieflyai_debug.html")
        debug_path.write_text(html_content, encoding="utf-8")
        click.echo(f"Debug: email HTML written to {debug_path.resolve()}")
    elif dry_run:
        click.echo("\n" + "=" * 60)
        click.echo(briefing)
        click.echo("=" * 60)
        click.echo("\n(Dry run — email not sent)")
    else:
        send_briefing(briefing, mode, config)
        logger.info("Briefing sent successfully!")


if __name__ == "__main__":
    cli()
