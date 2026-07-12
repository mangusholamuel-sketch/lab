# Sebei College Tegres Website

A static multi-page website for Sebei College Tegres, a college based in Tegres, Ethiopia.

## Pages

- `index.html` — Home page
- `about.html` — About Us
- `programs.html` — Academic Programs
- `staff.html` — Staff directory
- `contact.html` — Contact page
- `portal-login.html` — Student/parent portal login
- `portal-parent.html` — Parent portal dashboard
- `portal-admin.html` — Admin portal dashboard (uses Supabase)

## Assets

- `style.css` — Main stylesheet
- `js.js` — Shared JavaScript
- `sebei.jpg` — College image

## Running

The site is served with Python's built-in HTTP server on port 5000:

```
python3 -m http.server 5000
```

The workflow "Start application" is pre-configured to run this command automatically.

## Notes

- No build step required — pure HTML/CSS/JS.
- `portal-admin.html` loads `@supabase/supabase-js` from a CDN and will need Supabase credentials configured to function fully.

## User preferences
