#!/usr/bin/env python

# Copyright (c) 2025-2026, SkillfulElectro
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#     * Redistributions of source code must retain the above copyright notice,
#       this list of conditions and the following disclaimer.
#     * Redistributions in binary form must reproduce the above copyright
#       notice,this list of conditions and the following disclaimer in the
#       documentation and/or other materials provided with the distribution.
#     * Neither the name of the copyright holder nor the names of its
#       contributors may be used to endorse or promote products derived from
#       this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED.

import shutil
import sys
import time
from urllib.parse import quote_plus, urlparse, parse_qs

from playwright.sync_api import sync_playwright

__all__ = [
    'search',
    'lucky',
    'get_tbs',
    'find_browser',
]

_BROWSER_CACHE = None

_CHROMIUM_BROWSER_NAMES = (
    'chromium',
    'chromium-browser',
    'google-chrome',
    'google-chrome-stable',
    'chrome',
    'chrom',
    'microsoft-edge',
    'edge',
)

_FIREFOX_BROWSER_NAMES = (
    'firefox',
    'firefox-esr',
    'firefox-nightly',
)

if sys.platform == 'darwin':
    _CHROMIUM_MAC_PATHS = (
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
        '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    )
    _FIREFOX_MAC_PATHS = (
        '/Applications/Firefox.app/Contents/MacOS/firefox',
        '/Applications/Firefox Nightly.app/Contents/MacOS/firefox',
    )
elif sys.platform == 'win32':
    _CHROMIUM_WIN_PATHS = (
        'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
        'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    )
    _FIREFOX_WIN_PATHS = (
        'C:\\Program Files\\Mozilla Firefox\\firefox.exe',
        'C:\\Program Files (x86)\\Mozilla Firefox\\firefox.exe',
    )
else:
    _CHROMIUM_MAC_PATHS = ()
    _FIREFOX_MAC_PATHS = ()
    _CHROMIUM_WIN_PATHS = ()
    _FIREFOX_WIN_PATHS = ()

_CHROMIUM_STEALTH_ARGS = (
    '--no-sandbox',
    '--disable-blink-features=AutomationControlled',
    '--disable-dev-shm-usage',
    '--lang=en-US',
)

_DEFAULT_USER_AGENTS = {
    'chromium': (
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36'
    ),
    'firefox': (
        'Mozilla/5.0 (X11; Linux x86_64; rv:152.0) '
        'Gecko/20100101 Firefox/152.0'
    ),
}

_URL_TEMPLATE = (
    'https://www.google.{tld}/search'
    '?q={query}'
    '&hl={lang}'
    '&safe={safe}'
    '&num={num}'
    '&tbs={tbs}'
    '&cr={country}'
    '&filter=0'
    '&start={start}'
)

_URL_PARAMETERS = (
    'hl', 'q', 'num', 'start', 'tbs', 'safe', 'cr', 'filter')


def find_browser():
    """
    Find a usable browser executable on the system.

    Searches in order: Chromium/Chrome variants first, then Firefox variants,
    using PATH lookup and well-known platform-specific install locations.

    :rtype: tuple of (str, str) or None
    :return: (browser_type, executable_path) where browser_type is
             'chromium' or 'firefox'. Returns None if no browser found.
    """
    global _BROWSER_CACHE
    if _BROWSER_CACHE is not None:
        return _BROWSER_CACHE

    for name in _CHROMIUM_BROWSER_NAMES:
        path = shutil.which(name)
        if path:
            _BROWSER_CACHE = ('chromium', path)
            return _BROWSER_CACHE

    if sys.platform == 'darwin':
        for path in _CHROMIUM_MAC_PATHS:
            if shutil.which(path) or __import__('os').path.exists(path):
                _BROWSER_CACHE = ('chromium', path)
                return _BROWSER_CACHE
    elif sys.platform == 'win32':
        for path in _CHROMIUM_WIN_PATHS:
            if __import__('os').path.exists(path):
                _BROWSER_CACHE = ('chromium', path)
                return _BROWSER_CACHE

    for name in _FIREFOX_BROWSER_NAMES:
        path = shutil.which(name)
        if path:
            _BROWSER_CACHE = ('firefox', path)
            return _BROWSER_CACHE

    if sys.platform == 'darwin':
        for path in _FIREFOX_MAC_PATHS:
            if shutil.which(path) or __import__('os').path.exists(path):
                _BROWSER_CACHE = ('firefox', path)
                return _BROWSER_CACHE
    elif sys.platform == 'win32':
        for path in _FIREFOX_WIN_PATHS:
            if __import__('os').path.exists(path):
                _BROWSER_CACHE = ('firefox', path)
                return _BROWSER_CACHE

    return None


def _launch_browser(
    playwright, browser_type, exe_path, user_agent, stealth, headless,
):
    """Launch a browser instance and create a context."""
    if user_agent is None:
        user_agent = _DEFAULT_USER_AGENTS.get(
            browser_type, _DEFAULT_USER_AGENTS['chromium']
        )

    if browser_type == 'chromium':
        args = list(_CHROMIUM_STEALTH_ARGS) if stealth else []
        browser = playwright.chromium.launch(
            executable_path=exe_path,
            headless=headless,
            args=args,
        )
    else:
        browser = playwright.firefox.launch(
            executable_path=exe_path,
            headless=headless,
        )

    ctx = browser.new_context(user_agent=user_agent, locale='en-US')
    if stealth:
        ctx.add_init_script(
            "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
        )
    return browser, ctx


def _check_sorry(page):
    """True when the page is a Google captcha/sorry page."""
    if '/sorry/' in page.url.lower():
        return True
    try:
        body = page.inner_text('body', timeout=2000) if page.query_selector(
            'body'
        ) else ''
    except Exception:
        body = ''
    low = body.lower()
    return "Our systems have detected unusual traffic" in low


def filter_result(link, include_google_links=False):
    try:
        if link.startswith('/url?'):
            o = urlparse(link, 'http')
            params = parse_qs(o.query)
            if 'q' in params:
                link = params['q'][0]
            elif 'url' in params:
                link = params['url'][0]

        o = urlparse(link, 'http')
        if not o.netloc:
            return None
        if not include_google_links and 'google' in o.netloc:
            return None
        return link
    except Exception:
        return None


def get_tbs(from_date, to_date):
    """
    Helper function to format the tbs parameter.

    :param datetime.date from_date: Python date object.
    :param datetime.date to_date: Python date object.

    :rtype: str
    :return: Dates encoded in tbs format.
    """
    from_date = from_date.strftime('%m/%d/%Y')
    to_date = to_date.strftime('%m/%d/%Y')
    return 'cdr:1,cd_min:%(from_date)s,cd_max:%(to_date)s' % vars()


def search(query, tld='com', lang='en', tbs='0', safe='off', num=10, start=0,
           stop=None, pause=2.0, country='', extra_params=None,
           user_agent=None, verify_ssl=True, include_google_links=False,
           stealth=True, browser_type=None, exe_path=None,
           start_page_timeout=30000, selector_timeout=20000):
    """
    Search the given query string using Google.

    If Google returns a CAPTCHA, a visible browser window opens so you can
    solve it interactively. Once solved, the search continues in that same
    visible window for the rest of the session (which keeps the session
    authenticated and avoids being re-flagged as automated).

    :param str query: Query string. Must NOT be url-encoded.
    :param str tld: Top level domain.
    :param str lang: Language.
    :param str tbs: Time limits (i.e "qdr:h" => last hour,
        "qdr:d" => last 24 hours, "qdr:m" => last month).
    :param str safe: Safe search.
    :param int num: Number of results per page.
    :param int start: First result to retrieve.
    :param int stop: Last result to retrieve.
        Use None to keep searching forever.
    :param float pause: Lapse to wait between requests, in seconds.
    :param str country: Country or region to focus the search on.
    :param dict extra_params: A dictionary of extra HTTP GET parameters,
        which must be URL encoded. For example if you don't want Google to
        filter similar results you can set the extra_params to
        {'filter': '0'} which will append '&filter=0' to every query.
    :param str user_agent: User agent for the browser.
        Use None for a modern default.
    :param bool verify_ssl: No longer used. Present for backward compatibility.
    :param bool include_google_links: Includes links pointing to a Google
        domain. Defaults to False.
    :param bool stealth: Inject anti-detection scripts (default True).
    :param str browser_type: Force browser type ('chromium' or 'firefox').
        Auto-detected if None.
    :param str exe_path: Force browser executable path.
        Auto-detected if None.
    :param int start_page_timeout: Navigation timeout in milliseconds.
    :param int selector_timeout: Selector wait timeout in milliseconds.

    :rtype: generator of str
    :return: Generator (iterator) that yields found URLs.
        If the stop parameter is None the iterator will loop forever.
    """
    query = quote_plus(query)

    browser_info = find_browser()
    if browser_info is None:
        raise RuntimeError(
            'No supported browser found. Install Chromium, Chrome, '
            'or Firefox and ensure it is on your PATH.'
        )
    if browser_type is None:
        browser_type = browser_info[0]
    if exe_path is None:
        exe_path = browser_info[1]
    if stop is not None and stop < 0:
        raise ValueError('stop must be >= 0')
    if not extra_params:
        extra_params = {}

    for bp in _URL_PARAMETERS:
        if bp in extra_params:
            raise ValueError(
                'GET parameter "%s" is overlapping with '
                'the built-in GET parameter' % bp
            )

    count = 0
    hashes = set()

    def build_url(s):
        u = _URL_TEMPLATE.format(
            tld=tld, query=query, lang=lang, safe=safe,
            num=num, tbs=tbs, country=country, start=s,
        )
        for k, v in extra_params.items():
            u += '&%s=%s' % (quote_plus(k), quote_plus(v))
        return u

    current_start = start

    captcha_shown = False
    auth_cookies = None

    with sync_playwright() as pw:
        while stop is None or count < stop:
            url = build_url(current_start)
            last_count = count

            browser, ctx = _launch_browser(
                pw, browser_type, exe_path, user_agent, stealth,
                headless=True,
            )
            if auth_cookies:
                ctx.add_cookies(auth_cookies)

            page = ctx.new_page()
            try:
                page.goto(
                    url, timeout=start_page_timeout,
                    wait_until='domcontentloaded',
                )
            except Exception:
                ctx.close()
                browser.close()
                break

            if _check_sorry(page):
                ctx.close()
                browser.close()
                if not captcha_shown:
                    auth_cookies = _solve_captcha(
                        pw, browser_type, exe_path, url,
                    )
                    captcha_shown = True
                    if pause:
                        time.sleep(pause)
                    continue
                raise ConnectionError(
                    'Google returned a captcha page. '
                    'Your IP may be flagged as automated traffic.'
                )

            try:
                page.wait_for_timeout(
                    min(max(selector_timeout, 200), 2000)
                )
                locator = page.locator(
                    '#search a, #rso a, a[href]:has(h3), '
                    'a[href^="/url"], a[jsname]:has(h3)'
                )
                locator.first.wait_for(
                    timeout=selector_timeout, state='visible'
                )
            except Exception:
                pass

            hrefs = page.eval_on_selector_all(
                'a[href]',
                "els => els.map(e => e.getAttribute('href'))",
            ) or []

            page_anchors = 0
            for href in hrefs:
                link = filter_result(href, include_google_links)
                if not link:
                    continue
                h = hash(link)
                if h in hashes:
                    continue
                hashes.add(h)
                count += 1
                page_anchors += 1
                yield link
                if stop is not None and count >= stop:
                    ctx.close()
                    browser.close()
                    return

            ctx.close()
            browser.close()

            if page_anchors == 0 and last_count == count:
                break

            if pause:
                time.sleep(pause)

            if stop is not None and count >= stop:
                return

            current_start += num


def _solve_captcha(pw, browser_type, exe_path, search_url):
    """
    Open a visible browser to let the user solve Google's captcha.
    The user presses Enter when done, then the visible session continues
    headless with the authenticated cookies.
    """
    print(
        "\n" + "=" * 60 + "\n"
        "Google requires a CAPTCHA verification. A visible browser\n"
        "window has opened.\n\n"
        "  1. Solve the captcha in the browser.\n"
        "  2. When you see search results, return here and press Enter.\n"
        "\n"
        "The search will then continue in the background using the\n"
        "authenticated session.\n"
        + "=" * 60,
        file=sys.stderr,
    )

    browser, ctx = _launch_browser(
        pw, browser_type, exe_path, None, True, headless=False,
    )
    page = ctx.new_page()
    try:
        page.goto(search_url, timeout=60000, wait_until='domcontentloaded')
    except Exception:
        pass

    input("Press Enter after solving the captcha...")

    print("Resuming search...", file=sys.stderr)

    cookies = ctx.cookies()
    ctx.close()
    browser.close()
    return cookies


def lucky(*args, **kwargs):
    """
    Shortcut to single-item search.

    Same arguments as the main search function, but the return value changes.

    :rtype: str
    :return: URL found by Google.
    """
    return next(search(*args, **kwargs))