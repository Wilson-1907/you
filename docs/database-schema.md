# Database Schema

This document outlines the PostgreSQL (PostGIS) schema for the `indoornav-core` engine. It is divided into the Spatial Graph Layer (handling physical routing) and the Identity & Business Layer (handling access and tenant data).

## 1. Spatial Graph Layer (The Map)

### `buildings`

| Column          | Type     | Default     | Notes                                         |
| --------------- | -------- | ----------- | --------------------------------------------- |
| `id`            | integer  | (increment) | Primary Key                                   |
| `name`          | varchar  | -           | -                                             |
| `boundary_geom` | geometry | -           | Polygon, SRID 4326 (real-world GPS footprint) |
| `is_public`     | boolean  | `true`      | Determines global view access                 |

### `building_access`

| Column        | Type    | Notes                          |
| ------------- | ------- | ------------------------------ |
| `id`          | integer | Primary Key                    |
| `building_id` | integer | FK -> `buildings.id`           |
| `user_id`     | integer | FK -> `users.id`               |
| `role`        | varchar | `admin`, `editor`, or `viewer` |

### `access_points`

| Column        | Type     | Default     | Notes                                           |
| ------------- | -------- | ----------- | ----------------------------------------------- |
| `id`          | integer  | (increment) | Primary Key                                     |
| `building_id` | integer  | -           | FK -> `buildings.id`                            |
| `name`        | varchar  | -           | e.g., "Main Lobby"                              |
| `is_entrance` | boolean  | `true`      | -                                               |
| `is_exit`     | boolean  | `true`      | False for entrance-only gates                   |
| `geom`        | geometry | -           | Point, SRID 4326 (real-world GPS)               |
| `node_id`     | integer  | -           | FK -> `nodes.id` (Connects GPS to indoor graph) |

### `floors`

| Column            | Type    | Default     | Notes                                                         |
| ----------------- | ------- | ----------- | ------------------------------------------------------------- |
| `id`              | integer | (increment) | Primary Key                                                   |
| `building_id`     | integer | -           | FK -> `buildings.id`                                          |
| `floor_index`     | float   | -           | Vertical routing order (-1.0, 0.0, 1.0)                       |
| `floor_name`      | varchar | -           | UI display (e.g., "Ground")                                   |
| `is_default`      | boolean | `false`     | First floor shown in UI (Requires partial unique index)       |
| `image_url`       | varchar | -           | Map background                                                |
| `image_width`     | integer | -           | In pixels                                                     |
| `image_height`    | integer | -           | In pixels                                                     |
| `offset_x` / `y`  | integer | `0`         | Additive translation correction                               |
| `scale_x` / `y`   | float   | `1.0`       | Multiplicative correction                                     |
| `scale_ppm`       | float   | -           | **Pixels Per Meter** (Translates pixels to physical distance) |
| `gps_calibration` | jsonb   | `null`      | 3-pin affine calibration `{ anchors: { topLeft, ... } }`      |

### `nodes`

| Column             | Type     | Default     | Notes                                                   |
| ------------------ | -------- | ----------- | ------------------------------------------------------- |
| `id`               | integer  | (increment) | Primary Key                                             |
| `floor_id`         | integer  | -           | FK -> `floors.id`                                       |
| `geom`             | geometry | -           | SRID 0 (Pixel coordinates on the floor image)           |
| `label`            | varchar  | `null`      | Human-readable text for non-shop nodes                  |
| `node_type`        | varchar  | -           | `destination`, `intersection`, `transition`, `waypoint` |
| `access_level`     | varchar  | `public`    | `public`, `staff`, `post_security`, `guest`             |
| `is_active`        | boolean  | `true`      | False if temporarily closed                             |
| `is_accessible`    | boolean  | `true`      | False for turnstiles/tight gates                        |
| `transition_group` | varchar  | `null`      | Groups vertical nodes (e.g., "Elevator Bank A")         |

### `edges`

| Column          | Type     | Default     | Notes                                             |
| --------------- | -------- | ----------- | ------------------------------------------------- |
| `id`            | integer  | (increment) | Primary Key                                       |
| `source_node`   | integer  | -           | FK -> `nodes.id` (Legal entry point if one-way)   |
| `target_node`   | integer  | -           | FK -> `nodes.id` (Legal exit point if one-way)    |
| `weight`        | float    | -           | Routing cost (ST_Length/scale_ppm for flat)       |
| `is_oneway`     | boolean  | `false`     | True for escalators/gates                         |
| `path_type`     | varchar  | `flat`      | `flat`, `stairs`, `elevator`, `escalator`, `ramp` |
| `is_accessible` | boolean  | `true`      | False blocks wheelchair routing                   |
| `geom`          | geometry | `null`      | LineString, pixel space (Null for cross-floor)    |

---

## 2. Identity & Business Layer (Users & Shops)

### `users`

| Column                      | Type        | Notes                                               |
| --------------------------- | ----------- | --------------------------------------------------- |
| `id`                        | integer     | Primary Key                                         |
| `email`                     | varchar     | Unique                                              |
| `password_hash`             | varchar     | Nullable for OAuth users                            |
| `role`                      | varchar     | Global platform role (`super_admin`, `normal_user`) |
| `created_at` / `updated_at` | timestamptz | Requires `set_updated_at` DB trigger                |

### `oauth_accounts` & `refresh_tokens`

Handles stateless, cross-platform JWT token rotation and provider linking (`google`, `apple`). `refresh_tokens` tracks `family_id` for cascading revocation upon reuse detection.

### `shops`

| Column                     | Type        | Notes                                              |
| -------------------------- | ----------- | -------------------------------------------------- |
| `id`                       | integer     | Primary Key                                        |
| `building_id`              | integer     | FK -> `buildings.id` (Denormalized for read speed) |
| `node_id`                  | integer     | FK -> `nodes.id` (Physical destination bridge)     |
| `name`                     | varchar     | -                                                  |
| `category`                 | varchar     | e.g., Electronics, Cafe                            |
| `description` / `logo_url` | varchar     | UI Display Data                                    |
| `search_embedding`         | vector(768) | **pgvector** column for AI semantic search         |

### `tags` & `shop_tags` (Search Discovery)

| Table       | Column    | Type    | Notes                                                    |
| ----------- | --------- | ------- | -------------------------------------------------------- |
| `tags`      | `id`      | integer | Primary Key                                              |
| `tags`      | `name`    | varchar | Unique global dictionary keyword (e.g., "coffee", "atm") |
| `shop_tags` | `shop_id` | integer | FK -> `shops.id` (Part of Composite PK)                  |
| `shop_tags` | `tag_id`  | integer | FK -> `tags.id` (Part of Composite PK)                   |

### `shop_hours` & `shop_hours_exceptions`

Normalizes operating hours (0 = Sunday). Exceptions handle single-day overrides for holidays or temporary closures. API logic must handle overnight shifts when `close_time < open_time`.

### `shop_access`

| Column    | Type    | Notes                       |
| --------- | ------- | --------------------------- |
| `id`      | integer | Primary Key                 |
| `shop_id` | integer | FK -> `shops.id`            |
| `user_id` | integer | FK -> `users.id`            |
| `role`    | varchar | `owner`, `manager`, `staff` |

### `promotions`

| Column                    | Type        | Notes                           |
| ------------------------- | ----------- | ------------------------------- |
| `id`                      | integer     | Primary Key                     |
| `shop_id`                 | integer     | FK -> `shops.id`                |
| `title` / `description`   | varchar     | -                               |
| `start_time` / `end_time` | timestamptz | Enforces chronological validity |
| `is_active`               | boolean     | Default: `true`                 |
