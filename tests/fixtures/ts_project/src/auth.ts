// Authentication module
import { validateToken } from './validators';
import { User } from './models/user';

export class AuthService {
    private secret: string;

    constructor(secret: string) {
        this.secret = secret;
    }

    authenticate(token: string): boolean {
        return validateToken(token, this.secret);
    }

    getUser(id: number): User {
        return new User(id, 'test');
    }
}

export function createAuthMiddleware(secret: string) {
    return new AuthService(secret);
}
