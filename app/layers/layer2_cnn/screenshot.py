async def capture_screenshot(url, *, width=1280, height=720, timeout_ms=10000):
    """Capture a page screenshot using Playwright, returning PNG bytes or None."""
    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            try:
                page = await browser.new_page(viewport={"width": width, "height": height})
                await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                return await page.screenshot(type="png", full_page=False)
            finally:
                await browser.close()
    except Exception:
        return None