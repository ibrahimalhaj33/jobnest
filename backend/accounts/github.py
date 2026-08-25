"""
Importing a public GitHub profile into a resume.

GitHub's REST API serves public profile and repository data without a key, so
this runs with no credentials and no extra dependency beyond the standard
library. LinkedIn has no equivalent: their API is limited to approved partner
applications, so a LinkedIn profile is stored as a plain link instead.
"""

import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_ROOT = 'https://api.github.com'
TIMEOUT_SECONDS = 8
MAX_REPOS = 100


def _ssl_context():
    """
    Verify certificates against the operating system's trust store.

    Some machines run antivirus software that inspects HTTPS traffic by
    presenting its own root certificate. Windows accepts those certificates but
    OpenSSL, which Python uses by default, rejects them. Borrowing the system
    trust store keeps the import working on such machines; where truststore is
    unavailable the default verification is used unchanged.
    """
    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        return None


class GitHubError(Exception):
    """Raised when the profile cannot be read."""


def _get(url):
    request = Request(url, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'JobNest',
    })
    try:
        with urlopen(
            request, timeout=TIMEOUT_SECONDS, context=_ssl_context()
        ) as response:
            return json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        if exc.code == 404:
            raise GitHubError('That GitHub username does not exist.') from exc
        if exc.code == 403:
            raise GitHubError(
                'GitHub is rate limiting requests. Please try again shortly.'
            ) from exc
        raise GitHubError('GitHub could not be reached.') from exc
    except URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            raise GitHubError(
                'The secure connection to GitHub could not be verified on this '
                'machine. Check whether antivirus HTTPS scanning is enabled.'
            ) from exc
        raise GitHubError('GitHub could not be reached.') from exc
    except TimeoutError as exc:
        raise GitHubError('GitHub took too long to respond.') from exc
    except json.JSONDecodeError as exc:
        raise GitHubError('GitHub returned an unexpected response.') from exc


def fetch_profile(username):
    """
    Return the parts of a public GitHub profile that belong on a resume:
    the display name, bio, location and the languages used across repositories.
    """
    username = (username or '').strip().lstrip('@')
    if not username:
        raise GitHubError('Enter a GitHub username.')

    user = _get(f'{API_ROOT}/users/{username}')
    repos = _get(f'{API_ROOT}/users/{username}/repos?per_page={MAX_REPOS}&sort=updated')
    if not isinstance(repos, list):
        repos = []

    # Count languages so the most-used ones come first.
    language_counts = {}
    for repo in repos:
        language = repo.get('language')
        if language:
            language_counts[language] = language_counts.get(language, 0) + 1
    languages = sorted(language_counts, key=language_counts.get, reverse=True)

    top_repos = [
        {
            'name': repo.get('name'),
            'description': repo.get('description') or '',
            'language': repo.get('language') or '',
            'stars': repo.get('stargazers_count', 0),
            'url': repo.get('html_url'),
        }
        for repo in sorted(
            repos, key=lambda r: r.get('stargazers_count', 0), reverse=True
        )[:5]
    ]

    return {
        'username': user.get('login', username),
        'name': user.get('name') or '',
        'bio': user.get('bio') or '',
        'location': user.get('location') or '',
        'public_repos': user.get('public_repos', 0),
        'profile_url': user.get('html_url', f'https://github.com/{username}'),
        'languages': languages,
        'top_repos': top_repos,
    }


def build_experience_summary(profile):
    """Turn the fetched repositories into a short experience paragraph."""
    if not profile['top_repos']:
        return ''

    lines = [f'Public work on GitHub ({profile["public_repos"]} repositories):']
    for repo in profile['top_repos']:
        parts = [repo['name']]
        if repo['language']:
            parts.append(f'({repo["language"]})')
        if repo['description']:
            parts.append(f'- {repo["description"]}')
        lines.append(' '.join(parts))
    return '\n'.join(lines)
