# Enable YouTube Data API v3 - Step by Step

## Error Message
You're getting this error:
```
YouTube Data API v3 has not been used in project 428186483827 before or it is disabled.
```

This means your API key exists, but the YouTube Data API v3 isn't enabled for your project yet.

## Quick Fix (5 minutes)

### Step 1: Go to Google Cloud Console
Click this link to jump directly to the API page:
```
https://console.developers.google.com/apis/api/youtube.googleapis.com/overview?project=428186483827
```

Or manually:
1. Go to https://console.cloud.google.com/
2. Select your project (if prompted)
3. Search for "YouTube Data API v3"
4. Click on it

### Step 2: Enable the API
1. Click the **"ENABLE"** button (large blue button at the top)
2. Wait a few seconds for the confirmation
3. You should see "API enabled" message

### Step 3: Wait (Important!)
- Wait 1-2 minutes for the change to propagate
- Google's systems need time to apply the change

### Step 4: Try Again
Go back to the app and click "Harvest Channel" again. It should work now!

## If You Don't See an "Enable" Button

If you already clicked enable and still see the error:

1. Go to https://console.cloud.google.com/
2. Make sure you have the right **project selected** at the top
3. The project ID should be: `428186483827`
4. If not, click the project dropdown and select it
5. Then try the link above again

## If the API is Already Enabled

If you see "API enabled" but still get the error:

1. **Wait longer**: Sometimes it takes 5-10 minutes to fully propagate
2. **Restart the app**: Close `run_gui.py` and open it again
3. **Hard refresh**: Clear cache and try again

## Verify It's Working

After enabling:

1. Open the GUI again: `python .\run_gui.py`
2. Paste your API key if not already there: `YOUR_API_KEY_HERE`
3. Enter a channel URL (like `@averamusic`)
4. Click "Harvest Channel"

You should see:
```
[12:40:18] INFO: [API] YouTube API v3 initialized successfully
[12:40:18] INFO: Using official YouTube API v3 for harvesting...
[12:40:18] INFO: Channel found: Avera Music (150 videos)
[12:40:18] INFO: Fetching videos from playlist: ...
[12:40:20] INFO: Successfully harvested 150 videos using YouTube API
```

## What Was Happening

Your API key is valid ✅, but it's linked to a Google Cloud project that hasn't enabled the YouTube Data API v3 yet. This is a common setup step that sometimes gets skipped.

Think of it like:
- **API Key** = Your password/credentials ✅ (you have this)
- **API Enabled** = Permission to use the service ❌ (needs to be enabled)
- **Both together** = You can use the API ✅

## Support

If you still have issues after enabling:

1. Check that you're logged into the right Google account
2. Verify the project ID matches: `428186483827`
3. Try incognito/private browsing (clears cache)
4. Wait a few more minutes for propagation

The fix is just clicking one "Enable" button - you've got this! 🚀
