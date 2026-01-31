from playwright.sync_api import Page, expect, sync_playwright

def verify_dashboard_alert(page: Page):
    # 1. Arrange: Go to the dashboard.
    page.goto("http://localhost:8501")

    # 2. Act: Navigate to "Agent Intelligence".
    # Streamlit sidebar is usually a list of radio buttons or selects.
    # We can try to find the text "Agent Intelligence" and click it.
    # Depending on how st.sidebar.selectbox renders, it might be a div or label.
    # Let's try to find "Agent Intelligence" text.

    # Wait for the app to load
    page.wait_for_selector("text=Mission Status", timeout=10000)

    # Open sidebar if needed (on wide layout it's usually open)
    # Click the selectbox (it might be rendered as a dropdown)
    # Or just click the label "Agent Intelligence" if it's visible in the sidebar navigation.
    # In Streamlit, selectbox options are often in a list.

    # Let's try to click "Agent Intelligence" directly if it's visible.
    # If it's a selectbox, we might need to click the box first.

    # The selectbox label is "Navigation".
    page.get_by_label("Navigation").click()
    page.get_by_text("Agent Intelligence").click()

    # 3. Assert: Check for the alert.
    # st.error usually renders with a specific class or we can check for text.
    # We forced the text: "CRITICAL: Strategy stability"
    expect(page.get_by_text("CRITICAL: Strategy stability")).to_be_visible()

    # 4. Screenshot
    page.screenshot(path="/home/jules/verification/alert_verification.png")

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            verify_dashboard_alert(page)
            print("Verification passed!")
        except Exception as e:
            print(f"Verification failed: {e}")
            page.screenshot(path="/home/jules/verification/failure.png")
        finally:
            browser.close()
