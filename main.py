import asyncio
import copy
import html
import sys

import aiohttp
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties

import config
from currency import to_usd
from steam_api import fetch_discounted_games
from telegram_notifier import send_message
from storage import (
    get_arbitrage,
    load_state,
    remove_discount,
    save_state,
    set_arbitrage,
    set_discount,
    should_notify,
)


async def collect_all_regions(session: aiohttp.ClientSession) -> dict:
    regions_items = list(config.REGIONS.items())
    tasks = [
        fetch_discounted_games(
            session,
            cc=cc,
            lang=meta["lang"],
            page_size=config.PAGE_SIZE,
            max_pages=config.MAX_PAGES_PER_REGION,
        )
        for cc, meta in regions_items
    ]

    print(f"[main] Checking regions ({', '.join(cc for cc, _ in regions_items)}) in parallel...")
    results = await asyncio.gather(*tasks, return_exceptions=True)

    by_appid = {}
    for (cc, meta), games in zip(regions_items, results):
        if isinstance(games, Exception):
            print(f"[main] Region {cc}: data collection failed: {games}")
            continue
        for g in games:
            g["currency"] = meta["currency"]
            by_appid.setdefault(g["appid"], {})[cc] = g
        print(f"[main] Region {cc}: {len(games)} discounted games found")

    return by_appid


async def build_notifications(by_appid: dict, state: dict,
                              session: aiohttp.ClientSession) -> list:
    messages = []

    for appid, regions_data in by_appid.items():
        appid_key = str(appid)
        previous = copy.deepcopy(state.get(appid_key))
        name = regions_data[next(iter(regions_data))]["name"]

        current_regions = {
            cc: g["discount_percent"]
            for cc, g in regions_data.items()
            if g["discount_percent"] >= config.MIN_DISCOUNT_PERCENT
        }

        new_regions = {
            cc: discount
            for cc, discount in current_regions.items()
            if should_notify(state, appid_key, cc, discount)
        }

        if new_regions:
            region_info = []
            for cc in config.REGIONS:
                g = regions_data.get(cc)
                if g is None:
                    region_info.append(" • RU: Недоступна" if cc == "ru"
                                       else f" • {cc.upper()}: Неизвестно")
                elif g["discount_percent"] >= config.MIN_DISCOUNT_PERCENT:
                    region_info.append(
                        f" 💵 {cc.upper()}: -{g['discount_percent']}% -> "
                        f"{g['final_price']} {g['currency']} "
                        f"(Было {g['original_price']} {g['currency']})"
                    )
                else:
                    region_info.append(" • RU: Недоступно" if cc == "ru"
                                       else f" • {cc.upper()}: Неизвестно")

            msg = f"<b> • {html.escape(name, quote=False)}</b>\n" + "\n".join(region_info)

            arbitrage_text = await check_arbitrage(regions_data, state, appid_key, session)
            if arbitrage_text:
                msg += f"\n\n{arbitrage_text}"

            messages.append((appid_key, previous, msg))

        for cc, discount in current_regions.items():
            set_discount(state, appid_key, cc, discount, name)

        saved_regions = state.get(appid_key, {}).get("regions", {})
        for cc in list(saved_regions):
            if cc not in current_regions:
                remove_discount(state, appid_key, cc)

    return messages


async def check_arbitrage(regions_data: dict, state: dict, appid_key: str,
                          session: aiohttp.ClientSession) -> str | None:
    ccs = list(regions_data)
    usd_values = await asyncio.gather(
        *(
            to_usd(session, regions_data[cc]["final_price"], regions_data[cc]["currency"])
            for cc in ccs
        ),
        return_exceptions=True,
    )
    prices_usd = {
        cc: usd
        for cc, usd in zip(ccs, usd_values)
        if isinstance(usd, (int, float)) and usd > 0
    }

    if len(prices_usd) < 2:
        return None

    cheapest_cc = min(prices_usd, key=prices_usd.get)
    priciest_cc = max(prices_usd, key=prices_usd.get)
    cheap_price = prices_usd[cheapest_cc]
    expensive_price = prices_usd[priciest_cc]

    diff_percent = (expensive_price - cheap_price) / cheap_price * 100
    if diff_percent < config.MIN_ARBITRAGE_PERCENT:
        return None

    prev_arbitrage = get_arbitrage(state, appid_key)
    if prev_arbitrage is not None and abs(prev_arbitrage - diff_percent) <= 3:
        return None

    set_arbitrage(state, appid_key, diff_percent)

    return (
        f"<b>💰 Арбитраж:</b>"
        f"\n📉 Дешевле всего в {cheapest_cc.upper()} (~${cheap_price:.2f}), "
        f"\n📈 дороже в {priciest_cc.upper()} (~${expensive_price:.2f})"
        f"\n⚖️ Разница: {diff_percent:.0f}%"
    )


async def run_once(session: aiohttp.ClientSession, bot: Bot):
    state = load_state()
    by_appid = await collect_all_regions(session)
    messages = await build_notifications(by_appid, state, session)

    if not messages:
        print("[main] No new discounts found.")
    else:
        print(f"[main] Found {len(messages)} notifications, sending to Telegram...")
        for appid_key, previous, msg in messages:
            if not await send_message(bot, config.TELEGRAM_CHAT_ID, msg):
                if previous is None:
                    state.pop(appid_key, None)
                else:
                    state[appid_key] = previous
            await asyncio.sleep(1)

    save_state(state)


async def main():
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        print("[main] ERROR: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are not set in .env")
        sys.exit(1)

    bot = Bot(
        token=config.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML"),
    )

    try:
        async with aiohttp.ClientSession() as session:
            while True:
                try:
                    await run_once(session, bot)
                except Exception as e:
                    print(f"[main] Unexpected error: {e}")
                print(f"[main] Waiting {config.CHECK_INTERVAL_SECONDS} sec. until the next check...")
                await asyncio.sleep(config.CHECK_INTERVAL_SECONDS)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
