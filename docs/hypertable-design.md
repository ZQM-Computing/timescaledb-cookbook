# TimescaleDB hypertable design: chunks, compression, and continuous aggregates

> **Evidence boundary.** This page is design guidance written from the
> upstream TimescaleDB model. It is not runtime-validated in this
> repository: the only runnable pattern here generates hypertable DDL as
> text from a table specification and never connects to PostgreSQL. The
> README records extension verification on the fleet as pending. Verify
> function signatures and policy behaviour against the TimescaleDB version
> paired with your PostgreSQL major version before running anything.

## What a hypertable changes, and what it does not

A hypertable is an ordinary PostgreSQL table that TimescaleDB partitions
automatically by time into chunks, each chunk a real table underneath. You
insert, query, index, and join with normal SQL; the extension adds chunk
management, time-oriented functions, columnar compression for older chunks,
retention policies, and continuous aggregates. It does not change your data
model obligations: you still need a sensible schema, constraints, and
indexes, and every unique index or primary key on a hypertable must include
the partitioning column, which surprises people porting an existing table
with a surrogate-only primary key. Plan keys as (time, id) pairs from the
start rather than discovering the constraint during migration.

Converting an existing table with `create_hypertable` and data migration
enabled rewrites the table into chunks; on a large table that is a planned
maintenance operation with disk headroom, not a casual command. The offline
pattern in this repository generates the `create_hypertable` call as text
from a validated table name, time column, and chunk interval. Note its
boundary: identifiers are validated, but the interval text comes from the
specification, so generated DDL must only ever be built from trusted,
reviewed input and read by a human before execution. DDL generation is not
DDL approval.

## Choosing the chunk interval

The chunk time interval is the single most consequential setting. Too large,
and queries scan more data than they should, compression and retention act
in coarse steps, and dropping old data frees space rarely. Too small, and
the planner spends its time on thousands of chunks, indexes fragment, and
simple queries slow down. A common starting heuristic is to size chunks so
the actively written chunk plus its indexes fit comfortably in a fraction of
available memory, which for many sensor workloads lands between a day and a
month of data per chunk. Estimate from ingest rate, not hope: rows per day
times average row width, checked against the indexes you intend to build.
You can change the interval for future chunks later, but existing chunks
keep their boundaries, so a bad first choice lingers in the table's shape.

Add a space dimension only when you have evidence you need it — typically a
high-cardinality device or tenant column with queries that always filter on
it. Space partitioning multiplies chunk count and can easily make things
worse; time-only partitioning with a good composite index is the right
default for most observation data.

## Indexing and query shape

Index for the queries you actually run. The workhorse pattern is a composite
index leading with the entity column and then time descending, so "latest
reading per sensor" and "one sensor over a range" both stay fast. Verify
with `EXPLAIN` that time-range predicates exclude chunks rather than
scanning all of them; chunk exclusion depends on the planner seeing a
constant time bound, so wrapping the time column in a function in the
`WHERE` clause can silently defeat it. Use `time_bucket` for aggregation
windows instead of hand-rolled date truncation, and be explicit about
timezone handling: store timestamps with time zone, bucket in a named zone
where the business day matters, and never let session timezone settings
decide what a daily aggregate means.

For geospatial time series, PostGIS geometry columns coexist happily with
hypertables, but remember that spatial indexes are per chunk. A query with
both a tight time range and a spatial predicate is fast; a spatial query
across all time touches every chunk's index. Design reporting queries to
carry a time bound, or maintain a separate non-hypertable summary for
all-time spatial questions.

## Compression, retention, and continuous aggregates

Columnar compression is where TimescaleDB earns its keep on older data.
Enable compression with segment-by columns matching your common filters
(typically the device or series identifier) and order-by time descending,
then add a compression policy that converts chunks older than a chosen age.
Compressed chunks remain queryable with normal SQL, but updates and deletes
against them are restricted, so compress only data that has stopped
changing; late-arriving corrections to compressed ranges need a deliberate
decompression step. Measure the actual compression ratio on your data
before promising storage savings, and test representative queries against
compressed chunks, because segment-by choices decide whether they stay fast.

Retention policies drop whole chunks past an age limit, which is fast and
final. Pair them with an export or aggregate step if the raw data has any
audit value, and test the policy on a copy first: a retention job with the
wrong interval deletes history on schedule and without drama. Continuous
aggregates maintain materialized rollups — hourly or daily buckets — that
refresh incrementally under a policy. They are the right answer for
dashboards over long ranges, but they are eventually consistent within
their refresh window, so document the freshness lag wherever the numbers
are shown, and decide how late data is handled: refresh windows that ignore
late arrivals produce aggregates that quietly disagree with the raw table.

## Operations and security

Background jobs — compression, retention, aggregate refresh — run inside
the database under the TimescaleDB scheduler; monitor job history and
failures like any other production scheduler, because a silently failing
retention or refresh job presents as mysteriously stale dashboards or a
filling disk. Backups are PostgreSQL backups: physical backups or
`pg_dump` with the extension handled according to the vendor's documented
restore procedure, rehearsed on a separate instance with the same extension
version. Upgrades pair PostgreSQL and TimescaleDB versions; check the
compatibility matrix before a major PostgreSQL upgrade, not during it.
Finally, apply ordinary PostgreSQL access control: separate roles for
ingest, application reads, and administration, no application traffic as
superuser, and credentials in a secret manager rather than connection
strings in repositories. A hypertable full of sensor history is an asset;
treat access to it that way.
