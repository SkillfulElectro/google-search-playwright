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
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED.

import sys

from optparse import OptionParser, IndentedHelpFormatter

from googlesearch import search


class BannerHelpFormatter(IndentedHelpFormatter):

    def __init__(self, banner, *argv, **argd):
        self.banner = banner
        IndentedHelpFormatter.__init__(self, *argv, **argd)

    def format_usage(self, usage):
        msg = IndentedHelpFormatter.format_usage(self, usage)
        return '%s\n%s' % (self.banner, msg)


def main():

    formatter = BannerHelpFormatter(
        "Python script to use the Google search engine\n"
        "By SkillfulElectro\n"
        "https://github.com/SkillfulElectro/google-search-playwright\n"
    )
    parser = OptionParser(formatter=formatter)
    parser.set_usage("%prog [options] query")
    parser.add_option(
        '--tld', metavar='TLD', type='string', default='com',
        help="top level domain to use [default: com]")
    parser.add_option(
        '--lang', metavar='LANGUAGE', type='string', default='en',
        help="produce results in the given language [default: en]")
    parser.add_option(
        '--tbs', metavar='TBS', type='string', default='0',
        help="produce results from period [default: 0]")
    parser.add_option(
        '--safe', metavar='SAFE', type='string', default='off',
        help="kids safe search [default: off]")
    parser.add_option(
        '--country', metavar='COUNTRY', type='string', default='',
        help="region to restrict search on [default: not restricted]")
    parser.add_option(
        '--num', metavar='NUMBER', type='int', default=10,
        help="number of results per page [default: 10]")
    parser.add_option(
        '--start', metavar='NUMBER', type='int', default=0,
        help="first result to retrieve [default: 0]")
    parser.add_option(
        '--stop', metavar='NUMBER', type='int', default=0,
        help="last result to retrieve [default: unlimited]")
    parser.add_option(
        '--pause', metavar='SECONDS', type='float', default=2.0,
        help="pause between requests [default: 2.0]")
    parser.add_option(
        '--insecure', dest="verify_ssl", action='store_false', default=True,
        help="ignored, for backward compatibility [default: no]")
    parser.add_option(
        '--include', dest="include_google_links", action='store_true', default=False,
        help="Include links pointing to Google [default: no]")
    parser.add_option(
        '--no-stealth', dest="stealth", action='store_false', default=True,
        help="Disable anti-detection stealth mode [default: no]")
    parser.add_option(
        '--browser', metavar='BROWSER', type='string', default=None,
        help="force browser type: 'chromium' or 'firefox' [default: auto]")
    parser.add_option(
        '--exe', metavar='PATH', type='string', default=None,
        help="force browser executable path [default: auto]")
    (options, args) = parser.parse_args()
    query = ' '.join(args)
    if not query:
        parser.print_help()
        sys.exit(2)
    params = {
        'query': query,
        'tld': options.tld,
        'lang': options.lang,
        'tbs': options.tbs,
        'safe': options.safe,
        'num': options.num,
        'start': options.start,
        'stop': options.stop or None,
        'pause': options.pause,
        'country': options.country,
        'verify_ssl': options.verify_ssl,
        'include_google_links': options.include_google_links,
        'stealth': options.stealth,
        'browser_type': options.browser,
        'exe_path': options.exe,
    }

    for url in search(**params):
        print(url)
        try:
            sys.stdout.flush()
        except Exception:
            pass


if __name__ == '__main__':
    main()