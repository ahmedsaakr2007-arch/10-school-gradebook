# The sign-in screen and the translator it asked for

What happened, so the next person does not lose the hour we lost.

## The fault

Every staff door (teacher, school office) went to a blank page. Not an error, not a
stack trace, not a spinner: the page loaded, the scripts ran, and the screen stayed
white. The student and parent doors were fine, because they never reach the sign-in
screen.

The sign-in screen was written as:

```js
var T = CB.T_;
```

but this app's translator is `CB.T_` only inside `app-core.js`. At the point the
sign-in screen runs, `CB.T_` is undefined, so the first call to `T('Sign in')`
threw, the render stopped halfway, and the page was left blank. The other screens
never showed it because they are reached through paths that do not call the sign-in
screen first.

## The fix

Fall back to the plain label when the translator is not there, which is what every
other screen in the app already does:

```js
var T = (typeof CB.T_ === 'function' ? CB.T_ : function (x) { return x; });
```

The screen renders in English, and still translates when the translator is present.

## Why it matters beyond this screen

A blank page is the worst kind of failure to debug: nothing in the page says what
went wrong, and the console line that would have said it is a `TypeError` on a
missing function in a file nobody was looking at. Two things would have caught it
sooner:

- a check that opens each door and asserts the console rendered, not that the page
  returned 200. A page can return 200 and be blank.
- calling the translator through one accessor everywhere instead of reaching for
  `CB.T_` directly, so a missing translator degrades to English instead of throwing.

Both are now true: the doors are walked as part of the release check, and the
sign-in screen degrades instead of throwing.
