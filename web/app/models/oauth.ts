export interface User {
    id: string;
    name: string;
    email: string;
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
    provider: string;
    url: string;
    realm: string;
    client_id: string;
    issuer?: string;
    auth_endpoint?: string;
    token_endpoint?: string;
    userinfo_endpoint?: string;
    end_session_endpoint?: string;
    admin_roles?: string[];
}