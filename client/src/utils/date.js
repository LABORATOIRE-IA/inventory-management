// Formats a calendar date sent by the API as 'YYYY-MM-DD'.
// `new Date('YYYY-MM-DD')` parses that string as midnight UTC, so formatting it
// in the browser's time zone shows the previous day west of Greenwich.
// Formatting in UTC keeps the day exactly as the server sent it.
export function formatIsoDate(dateString, locale = 'en') {
  if (!dateString) return ''
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return dateString

  return date.toLocaleDateString(locale === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC'
  })
}
