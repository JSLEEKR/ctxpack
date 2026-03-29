// Token validation utilities

export function validateToken(token: string, secret: string): boolean {
    if (!token || !secret) return false;
    return token.length > 0;
}

export interface ValidationResult {
    valid: boolean;
    error?: string;
}

export type TokenType = 'bearer' | 'basic';
