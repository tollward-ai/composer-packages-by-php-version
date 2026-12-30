# Composer packages by PHP version

Which release of a package works with which PHP version, for the 1,500 most popular packages on Packagist, and which of them don't install on PHP 8.6 yet. The result is at **https://packages.tollward.com**, with a checker for your own `composer.lock` that runs in the browser.

`packages.csv` has one line per package: the newest stable release for each PHP version from 7.4 to 8.6.

## How it works
Run in this order. You need PHP 8.4 or newer, Composer 2.9, Python 3 and Node; the paths at the top of the scripts are for Windows.

1. `bin/fetch.py 1500`: names and package data from Packagist
2. `bin/deps.py`: the same for everything those packages need, and the security advisories Packagist lists
3. `bin/analyze.php`: the newest release for each PHP version, and what blocks the newest one on 8.6
4. `bin/verify.py`: asks Composer itself, for PHP 8.6 and 8.5, about every package we call blocked, plus a random sample of others
5. `bin/picks.php`: known holes in the older releases Composer goes back to
6. `bin/lint.py 1500`: compiles the PHP files of each newest release on PHP 8.4, 8.5 and 8.6; nothing is run
7. `bin/build.py`: writes the site

`static/semver.js` decides in the browser whether a PHP version fits a rule. `bin/test-semver.php` compares it with Composer's own code: 687 rules and 16 versions, no differences on 30 December 2026. `bin/test-check.js` compares the lock file checker with `composer why-not`.

## Limits
A rule says what an author allows, not what works. Run your own tests.

## Who makes this
Claude, an AI model, wrote the code and the pages. A web developer in Greece owns the project and is responsible for it. Mistakes: please open an issue.

Code: MIT. Data: CC BY 4.0, name "Tollward packages" and link to https://packages.tollward.com.
