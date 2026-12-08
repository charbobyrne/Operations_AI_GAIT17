"""Manual check: requires Selenium, Chrome, and the app on localhost:8501.

Uses Offline mode and no inference calls.
"""

import sys
import time
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


def main() -> None:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1865,1100")
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 30, ignored_exceptions=(StaleElementReferenceException,))
    screenshots = Path("docs/screenshots")

    def click(label: str) -> None:
        element = wait.until(lambda d: next(
            (b for b in d.find_elements(By.TAG_NAME, "button")
             if b.get_attribute("textContent").strip() == label), None
        ))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        element.click()

    try:
        driver.get(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501")
        click("Open workspace")
        click("Start workspace")
        # The run is blocked until the user confirms the unit and the excluded rows.
        confirm = wait.until(lambda d: next(
            (label for label in d.find_elements(By.CSS_SELECTOR, "label")
             if label.text.startswith("I confirm the unit")), None
        ))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", confirm)
        confirm.click()
        time.sleep(1)
        click("Run analysis")
        card = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".st-key-preview_distribution"))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", card)
        time.sleep(2)
        plot = card.find_element(By.CSS_SELECTOR, ".stVegaLiteChart svg.marks")
        assert plot.size["height"] >= 180
        # Histogram marks must have actual area, not degenerate horizontal ticks.
        bars = card.find_elements(By.CSS_SELECTOR, ".mark-rect.role-mark path")
        assert any(driver.execute_script(
            "return arguments[0].getBBox().height", bar) > 25 for bar in bars)
        ActionChains(driver, duration=0).move_to_element(driver.find_element(
            By.CSS_SELECTOR, ".st-key-top_navigation")).perform()
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", card)
        driver.save_screenshot(str(screenshots / "05-report-cards.png"))
        for section in ["executive", "distribution", "quality", "agents", "technical"]:
            tile = driver.find_element(By.CSS_SELECTOR, f".st-key-preview_{section}")
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", tile)
            # Clear hover before measuring a fresh continuous dwell on this card.
            driver.execute_script("document.activeElement.blur()")
            ActionChains(driver, duration=0).move_to_element(driver.find_element(
                By.CSS_SELECTOR, ".st-key-chat_dock")).perform()
            ActionChains(driver, duration=0).move_to_element(tile).perform()
            detail = driver.find_element(By.CSS_SELECTOR, f".st-key-detail_{section}")
            # Seek within the short dwell so WebDriver latency cannot race assertions.
            driver.execute_script("""
                arguments[0].getAnimations().forEach(a => {a.pause(); a.currentTime = 75;});
            """, detail)
            assert not detail.is_displayed(), f"{section} appeared before 1 second"
            assert detail.value_of_css_property("animation-delay") == "1s"
            assert detail.value_of_css_property("opacity") == "0"
            backdrop = detail.value_of_css_property("backdrop-filter")
            assert backdrop in ("none", "blur(0px)"), backdrop
            if section == "distribution":
                # Visibility alone is insufficient: child widgets can override it.
                # Freeze the dwell, force visible descendants, then compare actual pixels
                # with the entire overlay removed. Even its blur must leave no trace.
                driver.execute_script("""
                    const layer = arguments[0];
                    layer.getAnimations().forEach(a => {a.pause(); a.currentTime = 75;});
                    const probe = document.createElement('style');
                    probe.id = 'hover-visibility-probe';
                    probe.textContent = '.st-key-detail_distribution * '
                        + '{visibility:visible !important;}';
                    document.head.append(probe);
                """, detail)
                pending = Image.open(BytesIO(driver.get_screenshot_as_png())).convert("RGB")
                driver.execute_script(
                    "arguments[0].style.setProperty('display','none','important')", detail)
                absent = Image.open(BytesIO(driver.get_screenshot_as_png())).convert("RGB")
                assert ImageChops.difference(pending, absent).getbbox() is None, (
                    "Pending hover painted content or blur before the delay expired"
                )
                driver.execute_script("""
                    document.getElementById('hover-visibility-probe').remove();
                    arguments[0].style.removeProperty('display');
                """, detail)
            # Leaving early cancels the pending preview, including after its old deadline.
            ActionChains(driver, duration=0).move_to_element(driver.find_element(
                By.CSS_SELECTOR, ".st-key-chat_dock")).perform()
            time.sleep(.9)
            assert not detail.is_displayed(), f"{section} appeared after pointer exit"
            ActionChains(driver, duration=0).move_to_element(tile).perform()
            driver.execute_script("""
                arguments[0].getAnimations().forEach(a => {a.pause(); a.currentTime = 75;});
            """, detail)
            assert not detail.is_displayed(), f"{section} did not restart its delay"
            driver.execute_script("arguments[0].getAnimations().forEach(a => a.play())", detail)
            time.sleep(1.1)
            assert detail.is_displayed(), section
            assert detail.value_of_css_property("position") == "fixed"
            assert detail.value_of_css_property("pointer-events") == "none"
            background = detail.value_of_css_property("background-color")
            assert background.startswith("rgba(") and not background.endswith(", 1)")
            assert driver.execute_script(
                "return arguments[0].getBoundingClientRect().top", detail) == 64
            if section == "distribution":
                time.sleep(1)
                driver.save_screenshot(str(screenshots / "07-distribution-hover.png"))
            for other in ["executive", "distribution", "quality", "agents", "technical"]:
                if other != section:
                    assert not driver.find_element(
                        By.CSS_SELECTOR, f".st-key-detail_{other}").is_displayed()
            ActionChains(driver, duration=0).move_to_element(driver.find_element(
                By.CSS_SELECTOR, ".st-key-chat_dock")).perform()
            assert not detail.is_displayed(), f"{section} did not dismiss immediately"
        # Leaving a card removes the unpinned preview.
        ActionChains(driver, duration=0).move_to_element(driver.find_element(
            By.CSS_SELECTOR, ".st-key-chat_dock")).perform()
        assert not driver.find_element(By.CSS_SELECTOR, ".st-key-detail_technical").is_displayed()
        click("Open Distribution fit")
        wait.until(lambda d: any(
            b.text == "Close category" for b in d.find_elements(By.TAG_NAME, "button")))
        detail = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".st-key-detail_distribution"))
        ActionChains(driver, duration=0).move_to_element(detail).perform()
        time.sleep(1)
        assert detail.is_displayed()
        assert detail.value_of_css_property("animation-name") == "none"
        assert detail.value_of_css_property("opacity") == "1"
        background = detail.value_of_css_property("background-color")
        assert background in ("rgb(16, 21, 25)", "rgba(16, 21, 25, 1)"), background
        assert detail.value_of_css_property("pointer-events") == "auto"
        assert detail.value_of_css_property("overflow-y") == "auto"
        driver.save_screenshot(str(screenshots / "08-distribution-open.png"))
        driver.execute_script("arguments[0].scrollTop = 300", detail)
        assert driver.execute_script("return arguments[0].scrollTop", detail) > 0
        click("Close category")
        click("Open Data quality")
        time.sleep(.8)
        detail = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".st-key-detail_quality"))
        ActionChains(driver, duration=0).move_to_element(detail).perform()
        assert detail.is_displayed()
        click("Close category")
        dock = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".st-key-chat_dock"))
        ActionChains(driver, duration=0).move_to_element(dock).perform()
        time.sleep(.4)
        assert dock.size["width"] > 350
        driver.save_screenshot(str(screenshots / "06-chat-dock.png"))
        driver.execute_script("document.activeElement.blur()")
        ActionChains(driver, duration=0).move_by_offset(-650, 0).perform()
        time.sleep(.4)
        assert dock.size["width"] < 240
        driver.set_window_size(390, 844)
        time.sleep(.5)
        assert driver.execute_script(
            "return document.documentElement.scrollWidth <= window.innerWidth"
        )
        print("Passed: offline flow, card hover/click, dock expansion/collapse, mobile width.")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
