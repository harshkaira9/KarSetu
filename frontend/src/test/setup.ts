/**
 * Vitest global setup. Referenced by `vite.config.ts` (`test.setupFiles`).
 *
 * Extends Vitest's `expect` with the jest-dom matchers (`toBeInTheDocument`,
 * `toHaveAttribute`, …) and augments the corresponding TypeScript types. With
 * `globals: true` in the Vitest config, `@testing-library/react` also registers
 * its automatic `afterEach` cleanup, so rendered trees are unmounted between
 * tests without any per-file boilerplate.
 */
import "@testing-library/jest-dom/vitest";
