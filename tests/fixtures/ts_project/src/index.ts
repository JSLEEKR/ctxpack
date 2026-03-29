/**
 * Main entry point for the application.
 * Handles routing and middleware setup.
 */
import { AuthService, createAuthMiddleware } from './auth';

export const APP_VERSION = '1.0.0';

export function startApp(config: { secret: string }) {
    const auth = createAuthMiddleware(config.secret);
    return { auth, version: APP_VERSION };
}
