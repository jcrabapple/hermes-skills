#!/usr/bin/env python3
"""Mastodon signup approval assistant for your-instance.example.

Fetches pending account registrations, classifies them based on whether
the invite request mentions a DMV-area location, auto-rejects clear spam,
auto-approves DMV-area applicants, and escalates borderline cases to Jason.

DMV area = Maryland, Virginia, Washington DC, and nearby areas.

Exit codes: always 0 (never blocks the cron job)
Output: JSON on stdout
"""

import ipaddress
import json
import os
import re
import time
import urllib.request
import urllib.error
import uuid
from datetime import datetime, timezone

# Path to the disposable email domains blocklist from the canonical community repo:
# https://github.com/disposable-email-domains/disposable-email-domains
# Refreshed weekly via cron. Contains 8,200+ domains.
DISPOSABLE_DOMAINS_FILE = os.path.expanduser(
    "~/.hermes/skills/social-media/mastodon-admin/data/disposable_email_domains.txt"
)

# Tor bulk exit list, refreshed by ~/.hermes/scripts/refresh_signup_blocklists.py
# from https://check.torproject.org/torbulkexitlist. Arriving over Tor is not a
# violation on its own, but "Tor exit + no DMV connection anywhere in the request"
# has been the signature of every spam ring this instance has seen.
TOR_EXIT_FILE = os.path.expanduser(
    "~/.hermes/skills/social-media/mastodon-admin/data/tor_exit_nodes.txt"
)
TOR_BULK_EXIT_URL = "https://check.torproject.org/torbulkexitlist"
# Exit relays churn. A cache older than this gets a live re-check before any
# Tor-based rejection, so an IP that has since left the network cannot
# auto-reject a real neighbor.
TOR_CACHE_MAX_AGE_HOURS = 36

# Confirmed hosting ranges. Like Tor, a datacenter IP is only a rejection
# signal when the request has no DMV connection; local users on VPNs or
# self-hosted setups still follow the normal DMV approval path.
# ARIN NET-67-227-0-0-1 (Colocation America), confirmed for riley4855 on
# 2026-10-28 after a clean-sounding generic invite arrived from this range.
DATACENTER_NETWORKS = (
    (ipaddress.ip_network("67.227.0.0/17"), "Colocation America"),
)

INSTANCE = "your-instance.example"
API_BASE = f"https://{INSTANCE}/api/v1"
TOKEN_FILE = os.path.expanduser("~/.hermes/secrets/mastodon_token")

DMV_STATES = [
    r'\bmaryland\b', r'\bvirginia\b',
    r'\bwashington\s+dc\b', r'\bwashington\s+d\.c\.',
    r'\bwest\s+virginia\b',
    r'\bdelaware\b',
    r'\bpennsylvania\b',
]

# Two-letter DMV state abbreviations. Matched UPPERCASE-only against the
# original (case-preserving) invite text: lowercase "va"/"de"/"pa" collide
# with Spanish/French words and informal English, lowercase "dc"/"md" with
# unrelated acronyms. Uppercase keeps the real "I'm in MD" signal without
# auto-approving a Spanish speaker on "va". See classify_account().
DMV_STATE_ABBREVIATIONS = [
    r'\bMD\b', r'\bVA\b', r'\bDC\b', r'\bD\.C\.', r'\bWV\b',
    r'\bDE\b', r'\bPA\b',
]

# Location tokens that commonly appear in Mastodon usernames. Used as a
# secondary approval signal when the invite text doesn't mention a DMV
# location but the username clearly does (e.g. "vegan_baltimore",
# "dmvartist", "nova_writer"). Patterns must be unambiguous — no
# overlap with NON_DMV_LOCATIONS — to prevent spammer gaming.
#
# Rules of thumb for this list:
#   1. Only full city/region names — no state abbreviations (md/va/dc
#      collide with too many words like "admin", "vaper", "vacation").
#   2. No full state names (maryland/virginia could appear in non-location
#      usernames via topic keywords).
#   3. Drop names that are common surnames or generic English words
#      (fairfax, shaw, bowie, laurel, norfolk) — too easy to game.
#   4. Names must not collide with NON_DMV_LOCATIONS (no Portland, no
#      Cambridge, no Richmond TX, etc.).
#   5. Match as standalone tokens bounded by underscores, hyphens, or
#      string boundaries — never mid-word.
DMV_USERNAME_PATTERNS = [
    # Maryland
    r'(?:^|_|-)baltimore(?:_|-|$)',
    r'(?:^|_|-)silver[_-]?spring(?:_|-|$)',
    r'(?:^|_|-)bethesda(?:_|-|$)',
    r'(?:^|_|-)rockville(?:_|-|$)',
    r'(?:^|_|-)takoma[_-]?park(?:_|-|$)',
    r'(?:^|_|-)hyattsville(?:_|-|$)',
    r'(?:^|_|-)hagerstown(?:_|-|$)',
    r'(?:^|_|-)annapolis(?:_|-|$)',
    r'(?:^|_|-)gaithersburg(?:_|-|$)',
    r'(?:^|_|-)greenbelt(?:_|-|$)',
    r'(?:^|_|-)frederick(?:_|-|$)',  # MD city — most common usage in usernames
    # Virginia
    r'(?:^|_|-)arlington(?:_|-|$)',
    r'(?:^|_|-)alexandria(?:_|-|$)',
    r'(?:^|_|-)winchester(?:_|-|$)',
    r'(?:^|_|-)reston(?:_|-|$)',
    r'(?:^|_|-)herndon(?:_|-|$)',
    r'(?:^|_|-)mclean(?:_|-|$)',
    r'(?:^|_|-)tysons(?:_|-|$)',
    r'(?:^|_|-)manassas(?:_|-|$)',
    r'(?:^|_|-)leesburg(?:_|-|$)',
    r'(?:^|_|-)charlottesville(?:_|-|$)',
    r'(?:^|_|-)cville(?:_|-|$)',
    r'(?:^|_|-)harrisonburg(?:_|-|$)',
    r'(?:^|_|-)staunton(?:_|-|$)',
    r'(?:^|_|-)vabeach(?:_|-|$)',
    r'(?:^|_|-)va[_-]?beach(?:_|-|$)',
    r'(?:^|_|-)virginia[_-]?beach(?:_|-|$)',
    r'(?:^|_|-)fredericksburg(?:_|-|$)',
    r'(?:^|_|-)frontroyal(?:_|-|$)',
    r'(?:^|_|-)warrenton(?:_|-|$)',
    r'(?:^|_|-)culpeper(?:_|-|$)',
    # DC
    r'(?:^|_|-)georgetown(?:_|-|$)',
    r'(?:^|_|-)capitol[_-]?hill(?:_|-|$)',
    r'(?:^|_|-)navyyard(?:_|-|$)',
    r'(?:^|_|-)navy[_-]?yard(?:_|-|$)',
    r'(?:^|_|-)adamsmorgan(?:_|-|$)',
    r'(?:^|_|-)adams[_-]?morgan(?:_|-|$)',
    r'(?:^|_|-)columbia[_-]?heights(?:_|-|$)',
    r'(?:^|_|-)anacostia(?:_|-|$)',
    r'(?:^|_|-)dupont[_-]?circle(?:_|-|$)',
    r'(?:^|_|-)foggy[_-]?bottom(?:_|-|$)',
    # Regional shorthand
    r'(?:^|_|-)dmv(?:_|-|$)',
    r'(?:^|_|-)nova(?:_|-|$)',
    # WV panhandle (close enough to DMV community)
    r'(?:^|_|-)martinsburg(?:_|-|$)',
    r'(?:^|_|-)harpersferry(?:_|-|$)',
    r'(?:^|_|-)harper[_-]?s[_-]?ferry(?:_|-|$)',
    r'(?:^|_|-)charles[_-]?town(?:_|-|$)',
]

DMV_CITIES = [
    # DC
    r'\bwashington\b', r'\bgeorgetown\b', r'\bnavy\s+yard\b', r'\bcapitol\s+hill\b',
    r'\badams\s+morgan\b', r'\bdupont\b', r'\bduPont\b', r'\bshaw\b',
    r'\banacostia\b', r'\bcolumbia\s+heights\b',
    r'\bnoma\b', r'\bpenn\s+quarter\b', r'\bfoggy\s+bottom\b',
    r'\blogan\s+circle\b', r'\bu\s+street\b',
    # Maryland
    r'\bbaltimore\b', r'\bsilver\s+spring\b', r'\bcollege\s+park\b', r'\bfrederick\b',
    r'\bgaithersburg\b', r'\brockville\b', r'\bbethesda\b', r'\bchevy\s+chase\b',
    r'\btakoma\s+park\b', r'\bgreenbelt\b', r'\blaurel\b', r'\bbowie\b',
    r'\bannapolis\b', r'\bcolumbia\b', r'\bellicott\s+city\b', r'\bhoward\s+county\b',
    r'\bmontgomery\s+county\b', r'\bprince\s+george', r'\bpg\s+county\b',
    r'\bcharles\s+county\b', r'\bfrederick\s+county\b', r'\bcarroll\s+county\b',
    r'\bharford\s+county\b', r'\bwicomico\b', r'\bsalisbury\b', r'\bocean\s+city\b',
    r'\bhagerstown\b', r'\bcumberland\b', r'\baberdeen\b', r'\bbeltsville\b',
    r'\bclinton\b', r'\bupper\s+marlboro\b', r'\bglen\s+arden\b', r'\bseabrook\b',
    r'\blandover\b', r'\bhyattsville\b', r'\bmount\s+rainier\b', r'\bnew\s+carrollton\b',
    r'\beaston\b', r'\bst\s+michaels\b', r'\bcambridge\b', r'\boxford\b',
    r'\bbaltimore\s+county\b', r'\bharford\b', r'\bcalvert\b', r'\bst\s+mary',
    # Virginia
    r'\barlington\b', r'\balexandria\b', r'\bfairfax\b', r'\breston\b', r'\bherndon\b',
    r'\bvienna\b', r'\bfalls\s+church\b', r'\bmclean\b', r'\btysons\b', r'\bchantilly\b',
    r'\bcentreville\b', r'\bmanassas\b', r'\bwoodbridge\b', r'\bdale\s+city\b',
    r'\bfredericksburg\b', r'\brichmond\b', r'\bwinchester\b', r'\blynchburg\b',
    r'\bcharlottesville\b', r'\bharrisonburg\b', r'\bstaunton\b', r'\broanoke\b',
    r'\bblacksburg\b', r'\bnewport\s+news\b', r'\bhampton\b', r'\bnorfolk\b',
    r'\bvirginia\s+beach\b', r'\bchesapeake\b', r'\bsuffolk\b', r'\bportsmouth\b',
    r'\bfairfax\s+county\b', r'\bloudoun\b', r'\bprince\s+william\b',
    r'\barlington\s+county\b', r'\bhenrico\b', r'\bchesterfield\b',
    r'\bspringfield\b', r'\bburke\b', r'\bfranconia\b', r'\bkingstowne\b',
    r'\bleesburg\b', r'\bashburn\b', r'\bsterling\b', r'\bpurcellville\b',
    r'\bfront\s+royal\b', r'\bwarrenton\b', r'\bculpeper\b', r'\borange\b',
    r'\bclarendon\b', r'\bcrystal\s+city\b', r'\bpentagon\b',
    # WV panhandle
    r'\bmartinsburg\b', r'\bharpers\s+ferry\b', r'\bcharles\s+town\b',
    # General
    r'\bdmv\b', r'\bdmv\s+area\b', r'\bdmv\s+community\b',
    r'\bnational\s+capital\s+region\b', r'\bnova\b',
    r'\bmo\s+county\b',
    r'\bjhu\b', r'\bhopkins\b',
    r'\bgeorge\s+(mason|washington)\b', r'\bgmu\b',
    r'\bumd\b',
]

SPAM_PHRASES = [
    r'looking\s+to\s+connect\s+with\s+others',
    r'join\s+a\s+(friendly\s+)?community',
    r'participate\s+in\s+discussions',
    r'share\s+my\s+thoughts',
    r'looking\s+for\s+a\s+new\s+home',
    r'explore\s+(new\s+)?content',
    r'engage\s+with\s+(like-minded|others)',
    r'looking\s+for\s+a\s+place\s+to',
    r'connect\s+with\s+like\s*-?\s*minded',
    # Deliverability-probe style templated invites (2026-10-28 ring: 4x identical text)
    r'personal\s+account\s+for\s+reading\s+timelines',
    # Mastodon follower-farming / self-promotion patterns
    r'boosts?\s+(are\s+)?appreciated',
    r'please\s+boost',
    r'boost\s+for\s+boost',
    r'b4b\b',
    r'follow\s+for\s+follow',
    r'f4f\b',
    r'looking\s+for\s+mutuals',
    r'art\s+tag\s*:',  # self-promotional "art tag:" prefix
    r'commissions?\s+open',
    r'comms?\s+open',
    r'boost\s+my\s+',
    # C-suite / executive self-promotion (no DMV connection)
    r'\bCEO\s+(of|at)\b',
    r'\bhead\s+of\b',
    # Deliverability-probe spam ring (2026-09-08): bp-prefixed usernames from
    # the same IP, invite text literally "Automated protocol deliverability probe"
    r'automated\s+protocol\s+deliverability\s+probe',
    # "Developer interested in fediverse/decentralized" template ring (2026-10-02):
    # shared base Gmail with plus-tag variants, random usernames, verbatim invites
    r"i'?m\s+a\s+developer\s+interested\s+in\s+(the\s+)?(fediverse|decentralized\s+platforms)",
    r'developer\s+interested\s+in\s+decentralized\s+platforms',
    # Generic developer template reused by rejected riley4855 and alex5593
    # (2026-10-28/29); verbatim recurrence is the spam signal.
    r'i\s+am\s+a\s+developer\s+interested\s+in\s+tech\s+discussions\s+and\s+open\s+source\s+communities',
]

SPAM_TOPICS = [
    r'crypto', r'nft', r'blockchain', r'trading', r'forex', r'bitcoin',
    r'mining', r'airdrop', r'defi', r'seo', r'digital\s+marketing',
    r'backlink', r'affiliate',
    # vtuber / streaming promotion (common Mastodon spam on local instances)
    r'\bvtuber\b', r'\benvtuber\b', r'envtube',
    r'\bstan\s+account\b',
    # C-suite / business self-promotion with no local connection
    r'\bceo\b',
]

NON_DMV_LOCATIONS = [
    # International
    r'\bunited\s+kingdom\b', r'\blondon\b', r'\bscotland\b', r'\bglasgow\b',
    # 'england' added 2026-10: 'Salisbury, England' escalated because Salisbury MD
    # matched as a DMV city. UK countries/cities that don't collide with US places.
    # Excluded deliberately: birmingham (AL), bristol (VA/TN), newport (Wales vs RI).
    r'\bengland\b', r'\bbritain\b', r'\bwales\b', r'\bireland\b',
    r'\bdublin\b', r'\bedinburgh\b', r'\bmanchester\b', r'\bleeds\b',
    r'\bgermany\b', r'\bbrazil\b', r'\bindia\b', r'\bnigeria\b', r'\bpakistan\b',
    r'\bphilippines\b', r'\bjapan\b', r'\baustralia\b', r'\bnew\s+zealand\b',
    r'\bwight\b', r'\blanguedoc\b', r'\baotearoa\b', r'\bwellington\b',
    r'\bho\s+chi\s+minh\b', r'\bvietnam\b', r'\bsaigon\b',
    r'\blagos\b', r'\bkenya\b', r'\bnairobi\b',
    r'\bdubai\b', r'\bsydney\b', r'\bmelbourne\b',
    r'\btoronto\b', r'\bontario\b', r'\bcanada\b',
    # Latin America (2026-10: 'Bolivia (Plurinational State of)' LLM-persona
    # bot escalated). Excluded: chile (chile peppers), puerto rico (US
    # citizens live in the DMV).
    r'\bbolivia\b', r'\bargentina\b', r'\bperu\b', r'\becuador\b',
    r'\bcolombia\b', r'\bvenezuela\b', r'\buruguay\b', r'\bparaguay\b',
    r'\bmexico\b', r'\bguatemala\b', r'\bhonduras\b', r'\bnicaragua\b',
    r'\bpanama\b', r'\bcuba\b', r'\bjamaica\b', r'\bhaiti\b',
    r'\bguyana\b', r'\bsuriname\b', r'\bbelize\b', r'\bel\s+salvador\b',
    r'\bdominican\s+republic\b',
    # US states outside DMV area (two-letter codes live in
    # NON_DMV_ABBREVIATIONS below — never as lowercase patterns here)
    r'\bcalifornia\b', r'\bcali\b', r'\blos\s+angeles\b',
    r'\bsan\s+francisco\b', r'\bsan\s+diego\b',
    r'\bsacramento\b', r'\bsan\s+jose\b', r'\boakland\b', r'\bfresno\b',
    r'\bnew\s+york\b', r'\bnyc\b', r'\bmanhattan\b', r'\brooklyn\b',
    r'\bqueens\b', r'\bbronx\b', r'\bbuffalo\b', r'\balbany\b',
    r'\btexas\b', r'\baustin\b', r'\bhouston\b',
    r'\bdallas\b', r'\bsan\s+antonio\b', r'\bfort\s+worth\b', r'\bel\s+paso\b',
    r'\bflorida\b', r'\bmiami\b', r'\borlando\b',
    r'\btampa\b', r'\bjacksonville\b', r'\btallahassee\b',
    r'\bchicago\b', r'\billinois\b', r'\baurora\b', r'\bnaperville\b',
    r'\bseattle\b', r'\bwashington\s+state\b', r'\bportland\b', r'\boregon\b',
    r'\bphoenix\b', r'\barizona\b', r'\btucson\b', r'\bmesa\b',
    r'\bdenver\b', r'\bcolorado\b', r'\bboulder\b',
    r'\batlanta\b', r'\bgeorgia\b', r'\bsavannah\b',
    r'\bboston\b', r'\bmassachusetts\b', r'\bcambridge\b',
    r'\bdetroit\b', r'\bmichigan\b', r'\bgrand\s+rapids\b',
    r'\bminneapolis\b', r'\bminnesota\b', r'\bst\s+paul\b',
    r'\bkansas\s+city\b', r'\bmissouri\b', r'\bst\s+louis\b',
    r'\bnew\s+orleans\b', r'\blouisiana\b',
    r'\bnashville\b', r'\btennessee\b', r'\bmemphis\b',
    r'\bnorth\s+carolina\b', r'\bcharlotte\b', r'\braleigh\b',
    r'\bsouth\s+carolina\b', r'\bcharleston\b', r'\bcolumbia\s+sc\b',
    r'\bohio\b', r'\bcleveland\b', r'\bcolumbus\b', r'\bcincinnati\b',
    r'\bindianapolis\b', r'\bindiana\b',
    r'\bmilwaukee\b', r'\bwisconsin\b', r'\bmadison\b',
    r'\blas\s+vegas\b', r'\bnevada\b', r'\breno\b',
    r'\bsalt\s+lake\s+city\b', r'\butah\b',
    r'\balbuquerque\b', r'\bnew\s+mexico\b',
    r'\bomaha\b', r'\bnebraska\b',
    r'\boklahoma\b', r'\boklahoma\s+city\b', r'\btulsa\b',
    r'\bhonolulu\b', r'\bhawaii\b',
    r'\banchorage\b', r'\balaska\b',
    # Common non-DMV US cities
    r'\bphilly\b', r'\bphiladelphia\b', r'\bpittsburgh\b', r'\bpgh\b',
    r'\bnew\s+jersey\b', r'\bnewark\b', r'\bjersey\s+city\b',
    r'\bconnecticut\b', r'\bhartford\b',
    r'\brhode\s+island\b', r'\bprovidence\b',
    r'\bvermont\b', r'\bburlington\b',
    r'\bnew\s+hampshire\b',
    r'\bmaine\b', r'\bportland\s+me\b',
    r'\biowa\b', r'\bdes\s+moines\b',
    r'\bkansas\b', r'\bwichita\b',
    r'\barkansas\b', r'\blittle\s+rock\b',
    r'\bmississippi\b', r'\bjackson\s+ms\b',
    r'\balabama\b', r'\bbirmingham\b', r'\bmontgomery\b',
    r'\bkentucky\b', r'\blouisville\b', r'\blexington\b',
    r'\bidaho\b', r'\bboise\b',
    r'\bmontana\b', r'\bbillings\b',
    r'\bwyoming\b', r'\bcheyenne\b',
    r'\bsouth\s+dakota\b', r'\bnorth\s+dakota\b',
]

# Country-level non-DMV places that OVERRIDE a coincidental DMV city match.
# 'Salisbury, England' used to auto-approve because Salisbury MD is a DMV city
# and the DMV-approve check ran first. Only unambiguous country names here —
# no cities that collide with US places (london KY/OH, melbourne FL,
# wellington FL, toronto OH, ontario OR, sydney is also a name, dublin CA/OH).
INTERNATIONAL_NON_DMV = [
    r'\bengland\b', r'\bbritain\b', r'\bunited\s+kingdom\b',
    r'\bscotland\b', r'\bwales\b', r'\bireland\b',
    r'\bgermany\b', r'\bfrance\b', r'\bspain\b', r'\bitaly\b',
    r'\bbrazil\b', r'\bindia\b', r'\bnigeria\b', r'\bpakistan\b',
    r'\bphilippines\b', r'\bjapan\b', r'\bchina\b', r'\bkorea\b',
    r'\baustralia\b', r'\bvietnam\b', r'\bkenya\b', r'\bdubai\b',
]

# Two-letter state/country codes that are NOT common English words. Matched
# UPPERCASE-only against the original invite text, so "Austin, TX" rejects
# but "it's ok" / "coffee or tea" / "email me" never match. Codes that double
# as everyday words — in, ok, or, me, hi, la, ma, mo, oh, co, ms, id — are
# deliberately ABSENT: a false negative is cheap (the account escalates to
# Jason or gets caught by another signal), a false rejection loses a real
# neighbor. Added 2026-08-04 after "hejzul" was mis-flagged "Non-DMV: in, ok"
# for the English words in "ok, not in the profile".
NON_DMV_ABBREVIATIONS = [
    r'\bUK\b', r'\bSF\b', r'\bTX\b', r'\bFL\b', r'\bIL\b', r'\bAZ\b',
    r'\bGA\b', r'\bMI\b', r'\bMN\b', r'\bTN\b', r'\bNC\b', r'\bSC\b',
    r'\bWI\b', r'\bNV\b', r'\bUT\b', r'\bNM\b', r'\bNE\b', r'\bAK\b',
    r'\bNJ\b', r'\bCT\b', r'\bRI\b', r'\bVT\b', r'\bNH\b', r'\bIA\b',
    r'\bKS\b', r'\bAR\b', r'\bAL\b', r'\bKY\b', r'\bMT\b', r'\bWY\b',
    r'\bSD\b', r'\bND\b',
]

SPAM_EMAIL_DOMAINS = {
    # Throwaway domains that kept escalating before making the upstream list
    # (2026-10-06): haveship.com (@calton), deepora.store (@gag_yfog),
    # tuluyen.site (@dydij, Swedish bot), aozoratech.site (Tor bot, Sep),
    # pickmemail.com (@zofavyguf_j, fic-writer persona bot).
    'haveship.com', 'deepora.store', 'tuluyen.site', 'aozoratech.site',
    'pickmemail.com',
    # YouTube-ripper service domain used by the LLM-persona bot generator
    # (2026-10-10, xhgvwr4512@videosave.me). .me is NOT a cheap TLD in
    # general — only this specific domain.
    'videosave.me',
    'tmail.lt', 'tmail.com', 'ssanphone.me', 'thiefness.com', 'paratrabajar.xyz',
    'groklan.com', 'tmpmail.net', 'guerrillamail.com', 'mailinator.com',
    'tempmail.net', 'throwaway.email', 'getnada.com', 'temp-mail.org',
    'yopmail.com', 'sharklasers.com', 'guerrillamailblock.com', 'spam4.me',
    'dispostable.com', 'mintemail.com', 'mailnesia.com', 'trbvm.com',
    'fakeinbox.com', 'mailcatch.com', 'tempinbox.com', 'tmpmail.org',
    'emailfake.com', 'tempr.email', 'mohmal.com', 'dayrep.com',
    'i-love-you-3000.net', 'mozmail.com', 'passmail.net',
    # .nf disposable domains
    'free.nf', 'spammail.free.nf', 'cc.spammail.free.nf',
    # Anonymous/disposable domains seen in the wild
    'onionmail.org', '2mail.co', 'sontunca.com', 'mail2tor.co', 'choigi.com',
    # tmailor.com-family disposable (seen 2026-08-03: miocmk@benphim.com, Tor exit IP)
    'benphim.com', 'benphim.net',
    # .money TLD throwaway subdomains (seen 2026-07-09: sphinx.launders.money)
    'sphinx.launders.money',
    # Random-subdomain disposable providers
    'vtx.pbhak.dev',
    # Vortex temp email domains (dash.dino.icu verified disposable via verifymail.io, 2026-08-08)
    'dash.dino.icu',
    # mimimail.me — disposable inbox (seen 2026-08-27: bawyw_zapanev, Tor exit IP
    # 192.42.116.52); NOT in the upstream disposable-email-domains list as of that date
    'mimimail.me',
}

# Substrings that, if found in the email domain, indicate spam/disposable.
# Catches variants like cc.spammail.free.nf, anything.spammail.xyz, etc.
SPAM_EMAIL_DOMAIN_SUBSTRINGS = [
    'spammail', 'tempmail', 'tmpmail', 'throwaway', 'disposable',
    'fakeinbox', 'mailnesia', 'guerrilla', '10minutemail', 'mail2tor',
    # Catch-all for throwaway subdomains under sketchy TLDs (seen 2026-07-09:
    # sphinx.launders.money). "launders" is non-standard and only appears in
    # these disposable schemes. ".money" TLD is heavily abused for one-off
    # throwaway inboxes — block the whole TLD substring.
    'launders', '.money',
    # Random-subdomain disposable providers (e.g. vtx.pbhak.dev)
    'pbhak',
]

ADMIN_ACCOUNT_ID = "109423669136029020"

# Cache the disposable domain set so we only load once per run
_disposable_domains_cache = None


def load_disposable_domains():
    """Load disposable email domains from the canonical blocklist file.

    Combines domains from https://github.com/disposable-email-domains/disposable-email-domains
    (refreshed weekly) with the hardcoded SPAM_EMAIL_DOMAINS set for manually added entries
    that haven't made it into the upstream list yet.
    """
    global _disposable_domains_cache
    if _disposable_domains_cache is not None:
        return _disposable_domains_cache
    domains = set(SPAM_EMAIL_DOMAINS)
    if os.path.exists(DISPOSABLE_DOMAINS_FILE):
        with open(DISPOSABLE_DOMAINS_FILE) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    domains.add(line.lower())
    else:
        print(f"WARNING: {DISPOSABLE_DOMAINS_FILE} not found — using hardcoded set only",
              file=__import__('sys').stderr)
    _disposable_domains_cache = domains
    return domains


# Cache the Tor exit set (and one live-fetch result) per run
_tor_exits_cache = None
_tor_live_cache = None  # None = not attempted, False = unavailable, set = live list


def load_tor_exits():
    """Load the cached Tor bulk exit list. A missing file disables the check."""
    global _tor_exits_cache
    if _tor_exits_cache is not None:
        return _tor_exits_cache
    exits = set()
    if os.path.exists(TOR_EXIT_FILE):
        with open(TOR_EXIT_FILE) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    exits.add(line)
    else:
        print(f"WARNING: {TOR_EXIT_FILE} not found - Tor exit screening disabled",
              file=__import__('sys').stderr)
    _tor_exits_cache = exits
    return exits


def tor_cache_age_hours():
    """Age of the cached exit list in hours, or None when the file is absent."""
    try:
        return (time.time() - os.path.getmtime(TOR_EXIT_FILE)) / 3600.0
    except OSError:
        return None


def fetch_live_tor_exits():
    """Fetch the live bulk exit list. Returns a set, or None when unavailable.

    Memoized: at most one network call per run, and only when a cached hit
    needs confirming.
    """
    global _tor_live_cache
    if _tor_live_cache is not None:
        return _tor_live_cache or None
    try:
        req = urllib.request.Request(
            TOR_BULK_EXIT_URL,
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", "replace")
    except Exception:
        _tor_live_cache = False
        return None
    live = {ln.strip() for ln in body.splitlines()
            if ln.strip() and not ln.strip().startswith('#')}
    # A truncated response or an error page must never clear a real match.
    if len(live) < 100:
        _tor_live_cache = False
        return None
    _tor_live_cache = live
    return live


def account_ips(account):
    """Every IP the admin API reports for an account, primary IP first."""
    ips = []
    primary = (account.get("ip") or "").strip()
    if primary:
        ips.append(primary)
    for entry in account.get("ips") or []:
        ip = entry.get("ip") if isinstance(entry, dict) else entry
        ip = (ip or "").strip()
        if ip and ip not in ips:
            ips.append(ip)
    return ips


def datacenter_ip(account):
    """Return (provider, ip) for a confirmed hosting range, else (None, None)."""
    for ip in account_ips(account):
        try:
            address = ipaddress.ip_address(ip)
        except ValueError:
            continue
        for network, provider in DATACENTER_NETWORKS:
            if address in network:
                return provider, ip
    return None, None


def tor_exit_status(account):
    """Classify an account's IPs against the Tor exit list.

    Returns (state, ip):
      ("confirmed", ip)  - a Tor exit per a fresh cache or a live re-check
      ("unverified", ip) - cached hit, cache stale, live check unavailable
      ("no", None)       - no evidence, including a hit the live list cleared
    """
    exits = load_tor_exits()
    if not exits:
        return ("no", None)
    hit = next((ip for ip in account_ips(account) if ip in exits), None)
    if not hit:
        return ("no", None)
    age = tor_cache_age_hours()
    if age is not None and age <= TOR_CACHE_MAX_AGE_HOURS:
        return ("confirmed", hit)
    live = fetch_live_tor_exits()
    if live is None:
        return ("unverified", hit)
    return ("confirmed", hit) if hit in live else ("no", None)


def load_token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def api_request(endpoint, method="GET", fields=None):
    """Make an API request via curl.

    Cloudflare error 1010 blocks Python's urllib TLS fingerprint even with a
    browser User-Agent. Curl's TLS stack passes the same bot check.
    """
    import subprocess

    url = f"{API_BASE}/{endpoint}"
    token = load_token()
    cmd = ["curl", "-sS", "--max-time", "45", "-w", "\n%{http_code}",
           "-X", method, "-H", f"Authorization: Bearer {token}",
           "-H", "User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0"]
    if fields:
        for key, value in fields:
            cmd += ["--form-string", f"{key}={value}"]  # --form-string: literal value; -F would treat a leading @ (mention) as a file upload
    cmd.append(url)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        body, separator, code = proc.stdout.rpartition("\n")
        if not separator or not code.strip().isdigit():
            return {"error": proc.stderr.strip() or proc.stdout[:500]}, 0
        try:
            return json.loads(body), int(code)
        except json.JSONDecodeError:
            return {"error": body[:500]}, int(code)
    except Exception as e:
        return {"error": str(e)}, 0


def find_matches(text, patterns, case_sensitive=False):
    matches = []
    flags = 0 if case_sensitive else re.IGNORECASE
    for pattern in patterns:
        if re.search(pattern, text, flags):
            clean = pattern.replace(r'\b', '').replace(r'\s+', ' ')
            clean = clean.replace(r'\.', '').replace(r'-?\s*', ' ')
            # Username patterns carry token-boundary groups; strip them so a
            # reason string read by a human says "silver spring", not
            # "(?:^|_|-)silver[_-]?spring(?:_|-|$)".
            clean = clean.replace('(?:^|_|-)', '').replace('(?:_|-|$)', '')
            clean = clean.replace('[_-]?', ' ')
            clean = clean.strip()
            if clean not in matches:
                matches.append(clean)
    return matches


def _looks_like_keyboard_mash(text):
    """True when text looks like keyboard mash rather than human language.

    Deliberately conservative and only ever used in combination (username AND
    invite text must both be mash), so one quirky token can never reject a
    real person. Signals: no vowels at all, a 5+ consonant run, a short
    fragment repeated to fill the string ('ghfghfgh'), or a 4+ sequential run
    along a keyboard row ('fghj', 'wert').
    """
    s = re.sub(r"[^a-z]", "", text.lower())
    if len(s) < 6:
        return False
    if not (set(s) & set("aeiouy")):
        return True
    if re.search(r"[^aeiouy]{5,}", s):
        return True
    for period in range(1, len(s) // 2 + 1):
        if len(s) % period == 0 and s[:period] * (len(s) // period) == s:
            return True
    for row in ("qwertyuiop", "asdfghjkl", "zxcvbnm"):
        for i in range(len(row) - 3):
            if row[i : i + 4] in s:
                return True
    return False


def _looks_like_bot_email(username, email):
    """Mechanically-generated email fingerprint (2026-10, four confirmed rejects).

    Reject when the email is machine-shaped in BOTH parts:
      A) local-part is exactly the requested username + 2+ digits
         (same generator seed), AND the domain is either a cheap-TLD
         throwaway (thilaixe.online, deepora.store) or brand-impersonation
         (vssyoutube.com); OR
      B) local-part is random consonant junk (no vowels / <15% vowels,
         6+ chars with digits) at a cheap-TLD domain.
    Real people's addresses on real providers (gmail, icloud, university,
    corporate) don't match: their local parts rarely equal the requested
    username, and their domains never sit on cheap TLDs. Only ever called
    after every DMV/username signal has failed, so a genuine local with any
    location mention is untouched.
    """
    CHEAP_TLDS = (
        ".site", ".online", ".store", ".tech", ".xyz", ".top", ".icu",
        ".club", ".fun", ".shop", ".buzz", ".cfd", ".sbs", ".live", ".rest",
    )
    BRANDS = ("youtube", "google", "facebook", "amazon", "netflix",
              "microsoft", "instagram", "tiktok", "apple", "twitter")
    if "@" not in (email or ""):
        return False
    local, _, domain = email.rpartition("@")
    domain_l = domain.lower()
    local_l = local.lower()
    user_l = (username or "").lower()
    cheap = any(domain_l.endswith(t) for t in CHEAP_TLDS)
    brand_spoof = any(b in domain_l for b in BRANDS) and domain_l not in (
        "youtube.com", "googlemail.com", "google.com",
    )

    # A: username+digits local part on a throwaway or spoofed domain
    if user_l and local_l.startswith(user_l) and re.fullmatch(
            re.escape(user_l) + r"\d{2,}", local_l):
        if cheap or brand_spoof:
            return True

    # B: random junk local part at a cheap TLD — either no vowels at all,
    # or the classic generator pattern "letters + 3 or more trailing digits"
    # (pnsooc9103, ljbksf5816, lvipbl9386).
    if cheap and len(local_l) >= 6:
        vowels = sum(1 for c in local_l if c in "aeiouy")
        if vowels == 0 or re.fullmatch(r"[a-z]{3,12}\d{3,}", local_l):
            return True

    # C: brand-impersonation domain alone — vssyoutube.com burned us twice
    # (lvipbl9386, ppzzdu8703) with different local parts. No real address
    # lives at a lookalike of a major brand; the real domains are excluded
    # in brand_spoof above.
    if brand_spoof:
        return True
    return False


def classify_account(account):
    username = account.get("username", "unknown")
    email = account.get("email", "")
    invite_request = account.get("invite_request", "") or ""
    text_lower = invite_request.lower()
    username_lower = username.lower()
    email_domain = email.lower().split("@")[-1] if "@" in email.lower() else ""

    if account.get("id") == ADMIN_ACCOUNT_ID:
        return {"action": "skip", "reason": "Admin account"}

    dmv_matches = find_matches(text_lower, DMV_STATES + DMV_CITIES)
    # Two-letter DMV abbreviations: uppercase-only vs. original text (see
    # DMV_STATE_ABBREVIATIONS comment).
    dmv_matches += find_matches(invite_request, DMV_STATE_ABBREVIATIONS, case_sensitive=True)
    spam_phrase_matches = find_matches(text_lower, SPAM_PHRASES)
    spam_topic_matches = find_matches(text_lower, SPAM_TOPICS)
    all_spam_matches = spam_phrase_matches + spam_topic_matches
    non_dmv_matches = find_matches(text_lower, NON_DMV_LOCATIONS)
    # Two-letter non-DMV codes: uppercase-only vs. original text so common
    # English words (in/or/me/ok...) can never trigger a rejection.
    non_dmv_matches += find_matches(invite_request, NON_DMV_ABBREVIATIONS, case_sensitive=True)
    username_dmv_matches = find_matches(username_lower, DMV_USERNAME_PATTERNS)
    is_spam_email = email_domain in load_disposable_domains()
    # Also check for spam keywords anywhere in the email domain
    if not is_spam_email and email_domain:
        for substr in SPAM_EMAIL_DOMAIN_SUBSTRINGS:
            if substr in email_domain:
                is_spam_email = True
                email_domain = f"{email_domain} (matched: {substr})"
                break

    # Reject if disposable email — spammer incentive outweighs location signal.
    # This fires BEFORE DMV-area matches: AI-generated invite text that mentions
    # DMV locations should never override a known disposable email domain.
    if is_spam_email:
        return {"action": "reject", "reason": f"Disposable email domain: {email_domain}"}

    # Tor exit screening. A Tor signup that DOES claim a DMV connection (invite
    # text or username) goes to a human instead of being auto-approved or
    # auto-rejected, so a privacy-conscious local is never silently dropped.
    # EXCEPTION: an explicit non-DMV location wins over the DMV signal —
    # 'Salisbury, England' over Tor must reject, not escalate, even though
    # Salisbury MD is on the DMV city list.
    tor_state, tor_ip = tor_exit_status(account)
    if tor_state in ("confirmed", "unverified") and non_dmv_matches:
        if tor_state == "confirmed":
            return {
                "action": "reject",
                "reason": f"Non-DMV location: {', '.join(non_dmv_matches[:2])} (Tor exit IP {tor_ip})",
            }
        return {
            "action": "reject",
            "reason": f"Non-DMV location: {', '.join(non_dmv_matches[:2])} (cached Tor list stale)",
        }
    if tor_state in ("confirmed", "unverified") and (dmv_matches or username_dmv_matches):
        signal = ", ".join((dmv_matches + username_dmv_matches)[:2])
        stale = "" if tor_state == "confirmed" else " (cached list stale, unverified)"
        return {
            "action": "escalate",
            "reason": f"Tor exit IP {tor_ip}{stale} but claims DMV connection: {signal}",
        }

    # Explicit foreign country overrides a coincidental DMV city match:
    # 'Salisbury, England' must reject even though Salisbury MD is on the
    # DMV city list. Runs BEFORE the DMV approve. US non-DMV places are not
    # in this set, so relocation stories ('moving from Chicago to Arlington')
    # keep the normal approve path.
    intl_matches = find_matches(text_lower, INTERNATIONAL_NON_DMV)
    if intl_matches and (dmv_matches or username_dmv_matches):
        return {
            "action": "reject",
            "reason": f"Non-DMV location: {', '.join(intl_matches[:2])}",
        }

    # Primary: invite text mentions a DMV location.
    if dmv_matches:
        return {"action": "approve", "reason": f"DMV area mentioned: {', '.join(dmv_matches[:3])}"}

    # Reject if invite text explicitly names a non-DMV location — even if
    # the username contains a DMV city name. Prevents gaming the username
    # check by hiding a real location in invite text.
    if non_dmv_matches:
        return {"action": "reject", "reason": f"Non-DMV location: {', '.join(non_dmv_matches[:2])}"}

    # Reject obvious spam indicators even if username looks DMV-local.
    if len(all_spam_matches) >= 2:
        return {"action": "reject", "reason": f"Multiple spam indicators: {', '.join(all_spam_matches[:3])}"}

    if len(all_spam_matches) >= 1:
        return {"action": "reject", "reason": f"Spam indicator: {all_spam_matches[0]}"}

    if not invite_request.strip():
        return {"action": "reject", "reason": "Empty invite request"}

    # Tor exit and no DMV connection anywhere in the request. This is the case
    # that used to land in escalate as "no DMV area mentioned, no clear spam".
    if tor_state == "confirmed":
        return {
            "action": "reject",
            "reason": f"Signup from Tor exit IP {tor_ip}, no DMV connection",
        }
    if tor_state == "unverified":
        return {
            "action": "escalate",
            "reason": f"Tor exit IP {tor_ip} per cached list (stale, live check unavailable)",
        }

    # Secondary: username clearly references a DMV location. Only used when
    # invite text has no conflicting signals (non-DMV locations, spam,
    # disposable email all checked above).
    if username_dmv_matches:
        return {"action": "approve", "reason": f"DMV location in username: {', '.join(username_dmv_matches[:2])}"}

    # Confirmed datacenter range plus no DMV connection in either invite text
    # or username. This fires only after all location and spam checks, so the
    # hosting IP alone never rejects a genuine local signup.
    datacenter_provider, datacenter_ip_address = datacenter_ip(account)
    if datacenter_provider:
        return {
            "action": "reject",
            "reason": f"Datacenter signup from {datacenter_provider} IP {datacenter_ip_address}, no DMV connection",
        }

    # Mechanical-bot email fingerprint: username+digits local part on a
    # throwaway/brand-spoof domain, or random junk local part at a cheap TLD.
    # Four confirmed rejects before codifying (pfibhg, gag_yfog, lvipbl, BiqIraf-adjacent).
    if _looks_like_bot_email(username, email):
        return {
            "action": "reject",
            "reason": "Mechanical bot email fingerprint (username+junk pattern)",
        }

    # Gibberish reject: mash username AND mash invite text together is a
    # machine-generated signup (e.g. 'ghfghfgh' / 'fdfdfdfhgjhgopmlm'). Both
    # must be mash, so a single odd token never rejects a real person.
    if _looks_like_keyboard_mash(username) and _looks_like_keyboard_mash(invite_request):
        return {
            "action": "reject",
            "reason": "Gibberish username and invite request (keyboard mash)",
        }

    return {"action": "escalate", "reason": "No DMV area mentioned, no clear spam indicators"}


def execute_action(account_id, decision):
    action = decision["action"]
    results = {"action": action}

    if action == "approve":
        time.sleep(2)
        resp, code = api_request(f"admin/accounts/{account_id}/approve", method="POST")
        if code == 403:
            results["api_status"] = 200
            results["note"] = "Already approved"
        else:
            results["api_status"] = code

    elif action == "reject":
        time.sleep(2)
        resp, code = api_request(
            f"admin/accounts/{account_id}/reject",
            method="POST",
            fields=[("comment", decision["reason"])]
        )
        if code == 403:
            results["api_status"] = 200
            results["note"] = "Already rejected"
        else:
            results["api_status"] = code

    return results


def fetch_pending_accounts(limit=100, max_pages=20):
    """Fetch every pending (unapproved) local signup, paginating by max_id.

    The v1 admin API only permits the LEGACY BOOLEAN filters
    (local/remote/by_domain/active/pending/disabled/sensitized/silenced/
    suspended/username/display_name/email/ip/staff). `status=` is NOT in
    Api::V1::Admin::AccountsController::FILTER_PARAMS, so `?status=pending`
    is stripped by params.permit and the controller silently falls back to
    its defaults — {origin: 'local', status: 'active'} — i.e. every active
    local account, ordered id DESC. That is why the old query returned 40
    already-approved accounts: it was never filtering at all. It only
    appeared to work because new signups have the highest IDs and land at
    the top of the window; a burst of 40+ newer accounts would silently
    push an unactioned signup out of view.

    `pending=true` is the param that actually maps to status='pending'
    (AccountFilter -> User.pending -> approved = false). Verified against
    Mastodon v4.6.5 source; v1 LIMIT caps at 100.
    """
    accounts = []
    seen = set()
    max_id = None
    for _ in range(max_pages):
        path = f"admin/accounts?pending=true&limit={limit}"
        if max_id:
            path += f"&max_id={max_id}"
        batch, code = api_request(path)
        if code != 200 or not isinstance(batch, list):
            return accounts, code
        if not batch:
            break
        for acct in batch:
            acct_id = acct.get("id")
            if acct_id in seen:
                continue
            seen.add(acct_id)
            accounts.append(acct)
        if len(batch) < limit:
            break
        # Results are ordered id DESC; max_id is exclusive.
        max_id = batch[-1].get("id")
        if not max_id:
            break
    return accounts, 200


def main():
    accounts_data, code = fetch_pending_accounts()

    if code != 200 or not isinstance(accounts_data, list):
        print(json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": f"Failed to fetch pending accounts: HTTP {code}",
            "total_pending": 0, "auto_approved": 0, "auto_rejected": 0,
            "escalated": 0, "skipped": 0, "filter_faults": 0, "details": []
        }, indent=2))
        return

    if not accounts_data:
        print(json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_pending": 0, "auto_approved": 0, "auto_rejected": 0,
            "escalated": 0, "skipped": 0, "filter_faults": 0, "details": []
        }, indent=2))
        return

    details = []
    auto_approved = 0
    auto_rejected = 0
    escalated = 0
    skipped = 0
    filter_faults = 0

    for account in accounts_data:
        username = account.get("username", "unknown")
        account_id = account.get("id", "")
        email = account.get("email", "")
        invite_request = account.get("invite_request", "") or ""
        ip = account.get("ip", "")
        created_at = account.get("created_at", "")
        already_approved = account.get("approved", False)

        # Defensive guard. `pending=true` filters on User.pending
        # (approved = false), so an approved row arriving here means the
        # server-side filter regressed (param renamed, API change, proxy
        # rewriting the query). Skip it rather than re-actioning a settled
        # account, and count it as a filter fault instead of burying it in
        # routine "skipped" noise.
        if already_approved:
            filter_faults += 1
            details.append({
                "username": username, "account_id": account_id,
                "action": "skip",
                "reason": "approved=True returned by pending filter (filter fault)",
            })
            continue

        decision = classify_account(account)

        if decision["action"] in ("approve", "reject"):
            results = execute_action(account_id, decision)
            if decision["action"] == "approve":
                auto_approved += 1
            else:
                auto_rejected += 1
            details.append({
                "username": username, "account_id": account_id,
                "email": email, "invite_request": invite_request[:300],
                "ip": ip, "created_at": created_at,
                "action": decision["action"], "reason": decision["reason"],
                "api_status": results.get("api_status"), "note": results.get("note", ""),
            })
        elif decision["action"] == "skip":
            skipped += 1
            details.append({
                "username": username, "account_id": account_id,
                "action": "skip", "reason": decision["reason"],
            })
        else:
            escalated += 1
            details.append({
                "username": username, "account_id": account_id,
                "email": email, "invite_request": invite_request[:300],
                "ip": ip, "created_at": created_at,
                "action": "escalated", "reason": decision["reason"],
                "admin_url": f"https://your-instance.example/admin/accounts/{account_id}",
            })

    print(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_pending": len(accounts_data),
        "auto_approved": auto_approved,
        "auto_rejected": auto_rejected,
        "escalated": escalated,
        "skipped": skipped,
        "filter_faults": filter_faults,
        "details": details
    }, indent=2))


if __name__ == "__main__":
    main()
