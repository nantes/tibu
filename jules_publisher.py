#!/usr/bin/env python3
"""
Jules Publisher - Automates the "Publish" action in Jules web UI.
Uses Playwright to control the browser and click the publish button.

IMPORTANT: Requires Google authentication. On first run, you'll need to
log in manually. The browser state is saved for subsequent runs.
"""

import asyncio
import sys
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

# Browser state directory (to persist login)
STATE_DIR = Path.home() / ".jules_browser_state"
JULES_BASE_URL = "https://jules.google.com"

async def publish_session(session_id: str, headless: bool = False, timeout: int = 60) -> bool:
    """
    Navigate to a Jules session and click the Publish button.
    
    Args:
        session_id: The Jules session ID
        headless: Run browser in headless mode (requires prior login with visible browser)
        timeout: Max seconds to wait for elements
        
    Returns:
        True if publish was successful, False otherwise
    """
    session_url = f"{JULES_BASE_URL}/session/{session_id}"
    
    async with async_playwright() as p:
        # Use persistent context to keep login state
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=str(STATE_DIR),
            headless=headless,
            slow_mo=100,  # Slow down for visibility
        )
        
        page = browser.pages[0] if browser.pages else await browser.new_page()
        
        try:
            print(f"[Publisher] Navigating to {session_url}")
            await page.goto(session_url, wait_until="networkidle", timeout=timeout * 1000)
            
            # Wait for page to load
            await page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(2)  # Extra wait for dynamic content
            
            # Check if we need to log in (redirect to accounts.google.com)
            if "accounts.google.com" in page.url:
                print("[Publisher] Login required. Please log in manually...")
                print("[Publisher] Waiting up to 5 minutes for login...")
                # Wait for redirect back to Jules
                try:
                    await page.wait_for_url(f"**/session/{session_id}**", timeout=300000)
                    print("[Publisher] Login successful!")
                except PlaywrightTimeout:
                    print("[Publisher] Login timeout.")
                    return False
            
            # Look for the Publish button
            # Jules UI may have different button states, try multiple selectors
            publish_selectors = [
                'button:has-text("Publish")',
                'button:has-text("Publish branch")',
                '[data-testid="publish-button"]',
                'button[aria-label*="Publish"]',
                # Material UI style buttons
                '.mdc-button:has-text("Publish")',
            ]
            
            publish_btn = None
            for selector in publish_selectors:
                try:
                    publish_btn = await page.wait_for_selector(selector, timeout=5000)
                    if publish_btn:
                        print(f"[Publisher] Found publish button: {selector}")
                        break
                except PlaywrightTimeout:
                    continue
            
            if not publish_btn:
                # Maybe already published or no changes?
                page_content = await page.content()
                if "already published" in page_content.lower() or "no changes" in page_content.lower():
                    print("[Publisher] Session appears already published or has no changes.")
                    return True
                    
                # Take screenshot for debugging
                screenshot_path = STATE_DIR / f"debug_{session_id}.png"
                await page.screenshot(path=str(screenshot_path))
                print(f"[Publisher] Could not find Publish button. Screenshot saved to {screenshot_path}")
                return False
            
            # Click the publish button
            print("[Publisher] Clicking Publish...")
            await publish_btn.click()
            
            # Wait for confirmation or success state
            await asyncio.sleep(3)  # Wait for action to process
            
            # Look for success indicators
            success_selectors = [
                ':has-text("Published")',
                ':has-text("Success")',
                ':has-text("Branch created")',
                ':has-text("Changes published")',
            ]
            
            for selector in success_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=10000)
                    print(f"[Publisher] Success! Found: {selector}")
                    return True
                except PlaywrightTimeout:
                    continue
            
            # If no explicit success, assume it worked if no error
            print("[Publisher] Publish clicked, assuming success.")
            return True
            
        except PlaywrightTimeout as e:
            print(f"[Publisher] Timeout error: {e}")
            return False
        except Exception as e:
            print(f"[Publisher] Error: {e}")
            return False
        finally:
            await browser.close()


async def login_to_jules():
    """Launch browser for manual login. State is saved for future use."""
    print("[Publisher] Opening browser for Google login...")
    print("[Publisher] Please log in, then the browser will close automatically.")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=str(STATE_DIR),
            headless=False,
        )
        
        page = browser.pages[0] if browser.pages else await browser.new_page()
        await page.goto(JULES_BASE_URL)
        
        # Wait for user to complete login (detect when on main Jules page)
        try:
            await page.wait_for_url("**/session**", timeout=300000)  # 5 min
            print("[Publisher] Login successful! Browser state saved.")
        except PlaywrightTimeout:
            # Check if on main page anyway
            if "jules.google.com" in page.url:
                print("[Publisher] Appears logged in. Saving state.")
            else:
                print("[Publisher] Login not completed.")
        
        await browser.close()


def sync_publish(session_id: str, headless: bool = False) -> bool:
    """Synchronous wrapper for publish_session."""
    return asyncio.run(publish_session(session_id, headless))


def sync_login():
    """Synchronous wrapper for login."""
    asyncio.run(login_to_jules())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python jules_publisher.py <session_id>")
        print("       python jules_publisher.py --login  (for first-time setup)")
        sys.exit(1)
    
    if sys.argv[1] == "--login":
        sync_login()
    else:
        session_id = sys.argv[1]
        success = sync_publish(session_id, headless=False)
        sys.exit(0 if success else 1)
