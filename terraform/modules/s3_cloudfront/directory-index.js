// CloudFront supplies the query string separately from request.uri.
function handler(event) {
  var request = event.request
  var page = /^\/(publications|events-reports|contact)\/?$/.exec(request.uri)
  if (page) {
    request.uri = '/' + page[1] + '/index.html'
  }
  return request
}
