package de.sdlc.examples.feed;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class EventFeedClientTest {

    private static final String TOKEN = "cst-test-secret";

    private HttpServer server;
    private AtomicReference<String> requestPath;
    private AtomicReference<String> requestToken;
    private int responseStatus;
    private String responseBody;

    @BeforeEach
    void startServer() throws IOException {
        requestPath = new AtomicReference<>();
        requestToken = new AtomicReference<>();
        responseStatus = 200;
        responseBody = """
                {"events":[{"seq":42,"event_id":"00000000-0000-4000-8000-000000000001"}],
                 "next_cursor":42,"has_more":false}
                """;
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/events", exchange -> {
            requestPath.set(exchange.getRequestURI().toString());
            requestToken.set(exchange.getRequestHeaders().getFirst("X-Company-Mcp-Token"));
            byte[] body = responseBody.getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(responseStatus, body.length);
            try (var output = exchange.getResponseBody()) {
                output.write(body);
            }
        });
        server.start();
    }

    @AfterEach
    void stopServer() {
        server.stop(0);
    }

    @Test
    void sendsScopedRequestAndParsesCursorPage() throws Exception {
        EventFeedClient.FeedPage page = client().readPage(7, 100, List.of("release.deployed"));

        assertEquals(TOKEN, requestToken.get());
        assertTrue(requestPath.get().contains("types=release.deployed"));
        assertTrue(requestPath.get().contains("after=7"));
        assertTrue(requestPath.get().contains("limit=100"));
        assertEquals(1, page.events().size());
        assertEquals(42, page.nextCursor());
        assertFalse(page.hasMore());
    }

    @Test
    void rejectsServerErrorsWithoutLeakingTheToken() {
        responseStatus = 403;
        IOException error = assertThrows(IOException.class,
                () -> client().readPage(0, 100, List.of("release.deployed")));

        assertTrue(error.getMessage().contains("403"));
        assertFalse(error.getMessage().contains(TOKEN));
    }

    @Test
    void validatesRequestBoundsBeforeSending() {
        assertThrows(IllegalArgumentException.class,
                () -> client().readPage(-1, 100, List.of("release.deployed")));
        assertThrows(IllegalArgumentException.class,
                () -> client().readPage(0, 501, List.of("release.deployed")));
        assertThrows(IllegalArgumentException.class,
                () -> client().readPage(0, 100, List.of("Release.Deployed")));
    }

    private EventFeedClient client() {
        return new EventFeedClient(URI.create("http://127.0.0.1:" + server.getAddress().getPort()), TOKEN);
    }
}
