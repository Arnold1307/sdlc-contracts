# sdlc-outbox

Maven artifact `de.sdlc:sdlc-outbox:0.3.0` provides JDBC and in-memory outbox stores for Java senders.
The Maven coordinates and GitHub Packages destination are configured in `pom.xml`. The artifact is
not published by CI on ordinary branch builds or pull requests.

## Delivery and concurrency contract

- PostgreSQL relays atomically lease due rows with `FOR UPDATE SKIP LOCKED`; the default relay lease is
  two minutes. Expired leases are reclaimable after a process exits unexpectedly.
- The transport adapter receives the expected event ID and must parse and validate `sdlc-receipt/v1`.
  It may return `ACCEPTED` or `DUPLICATE` only when the receipt status and `event_id` match. A mismatched
  or malformed receipt becomes a visible dead letter and is never counted as delivered.
- Network errors, timeouts, HTTP 5xx, and HTTP 429 are retryable. Retry delay doubles from 2 seconds to
  a five-minute cap. A valid permanent `rejected` receipt and other permanent HTTP 4xx responses are
  dead-lettered for operator review.
- Delivery is at least once. If a recipient accepted an event but the sender timed out before reading
  the receipt, the event is retried; the receiver must use `event_id` for idempotency.
- `JdbcOutboxStore.enqueue(Connection, entry)` writes through the caller's non-autocommit connection.
  The caller owns the connection and transaction; commit or rollback the business change and outbox row
  together. The original `enqueue(entry)` overload remains available and uses its own connection.

## Consumer setup

Published artifacts are hosted in GitHub Packages. Configure a Maven repository with the same URL as
`distributionManagement` and authenticate outside source control with a read-capable package token.

```xml
<dependency>
  <groupId>de.sdlc</groupId>
  <artifactId>sdlc-outbox</artifactId>
  <version>0.3.0</version>
</dependency>
```

For local development, build and install the package with `mvn -B -f java-outbox/pom.xml install`.
The `Publish Java Outbox` workflow publishes only an explicit `sdlc-outbox-v<version>` tag. Do not
create that tag until the package is reviewed and release approval is given.

## Local verification

Run `mvn -B -f java-outbox/pom.xml verify`. The JDBC tests use PostgreSQL through Testcontainers.
