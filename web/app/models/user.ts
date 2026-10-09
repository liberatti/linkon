export interface User {
    id?: string;
    username: string;
    name?: string;
    email?: string;
    role?: string;
    domain?: string;
    groups?: string[];
    provider?: string;
}
