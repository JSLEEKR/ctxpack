// User model

export class User {
    id: number;
    name: string;

    constructor(id: number, name: string) {
        this.id = id;
        this.name = name;
    }

    deactivate(): void {
        // deactivate user
    }
}

export interface UserProfile {
    displayName: string;
    avatar: string;
}
