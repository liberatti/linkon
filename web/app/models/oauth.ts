export interface User {
    id: string;
    email: string;
    name: string;
    email_verified: boolean;
    sub?: string;
    username?: string;
    firstName?: string;
    lastName?: string;
    given_name?: string;
    family_name?: string;
    preferred_username?: string;
    role?: string;
}

export interface OIDCToken {
    id_token: string;
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
    status: boolean;
    created_on: string;
}

export interface OIDCConfig {
    client_id: string;
    provider: string;
    url: string;
}