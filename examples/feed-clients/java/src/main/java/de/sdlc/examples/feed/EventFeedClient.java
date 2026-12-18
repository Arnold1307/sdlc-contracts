package de.sdlc.examples.feed;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/** Minimal Java 21 client for one page of the company-mcp event feed. */
public final class EventFeedClient {

    private static final int MAX_LIMIT = 500;
    private static final int MAX_TYPES = 50;
    private static final Pattern EVENT_TYPE = Pattern.compile("[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*");
    private static final String TOKEN_HEADER = "X-Company-Mcp-Token";

    private final HttpClient httpClient;
    private final URI endpoint;
    private final String token;
    private final ObjectMapper objectMapper;

    public EventFeedClient(URI baseUri, String token) {
        this(HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build(),
                baseUri, token, new ObjectMapper());
    }

    EventFeedClient(HttpClient httpClient, URI baseUri, String token, ObjectMapper objectMapper) {
        if (httpClient == null || objectMapper == null) {
            throw new IllegalArgumentException("HTTP client and JSON mapper are required");
        }
        if (baseUri == null || !("http".equalsIgnoreCase(baseUri.getScheme())
                || "https".equalsIgnoreCase(baseUri.getScheme()))
                || baseUri.getHost() == null || baseUri.getUserInfo() != null
                || baseUri.getQuery() != null || baseUri.getFragment() != null) {
            throw new IllegalArgumentException("baseUri must be an HTTP(S) URL without credentials or query");
        }
        if (token == null || token.isBlank()) {
            throw new IllegalArgumentException("service token is required");
        }
        String base = baseUri.toString();
        URI normalizedBase = URI.create(base.endsWith("/") ? base : base + "/");
        this.httpClient = httpClient;
        this.endpoint = normalizedBase.resolve("api/v1/events");
        this.token = token;
        this.objectMapper = objectMapper;
    }

    public FeedPage readPage(long after, int limit, List<String> types)
            throws IOException, InterruptedException {
        if (after < 0 || limit < 1 || limit > MAX_LIMIT) {
            throw new IllegalArgumentException("after or limit is outside the feed bounds");
        }
        List<String> eventTypes = types == null ? List.of() : new ArrayList<>(types);
        if (eventTypes.size() > MAX_TYPES
                || eventTypes.stream().anyMatch(type -> type == null || !EVENT_TYPE.matcher(type).matches())) {
            throw new IllegalArgumentException("types contains an invalid event type");
        }
        eventTypes = List.copyOf(eventTypes);

        List<String> query = new ArrayList<>();
        for (String eventType : eventTypes) {
            query.add("types=" + encode(eventType));
        }
        query.add("after=" + after);
        query.add("limit=" + limit);
        URI requestUri = URI.create(endpoint + "?" + String.join("&", query));
        HttpRequest request = HttpRequest.newBuilder(requestUri)
                .timeout(Duration.ofSeconds(30))
                .header("Accept", "application/json")
                .header(TOKEN_HEADER, token)
                .GET()
                .build();
        HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
        if (response.statusCode() != 200) {
            throw new IOException("Event feed returned HTTP " + response.statusCode());
        }
        return parsePage(response.body());
    }

    private FeedPage parsePage(String body) throws IOException {
        JsonNode root = objectMapper.readTree(body);
        if (root == null || !root.isObject()
                || !root.path("events").isArray()
                || !root.path("next_cursor").canConvertToLong()
                || !root.path("next_cursor").isIntegralNumber()
                || !root.path("has_more").isBoolean()) {
            throw new IOException("Event feed returned an invalid page");
        }
        List<JsonNode> events = new ArrayList<>();
        for (JsonNode event : root.path("events")) {
            if (!event.isObject()) {
                throw new IOException("Event feed returned an invalid event");
            }
            events.add(event);
        }
        long nextCursor = root.path("next_cursor").longValue();
        if (nextCursor < 0) {
            throw new IOException("Event feed returned a negative cursor");
        }
        return new FeedPage(events, nextCursor, root.path("has_more").booleanValue());
    }

    private static String encode(String value) {
        return URLEncoder.encode(value, StandardCharsets.UTF_8);
    }

    public record FeedPage(List<JsonNode> events, long nextCursor, boolean hasMore) {
        public FeedPage {
            events = List.copyOf(events);
            if (nextCursor < 0) {
                throw new IllegalArgumentException("nextCursor cannot be negative");
            }
        }
    }
}
