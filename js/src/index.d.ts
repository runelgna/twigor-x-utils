export declare const SNOWFLAKE_EPOCH_MS: number;
export declare const FIRST_SNOWFLAKE_ID: bigint;
export declare const MAX_POST_LENGTH: number;
export declare const URL_LENGTH: number;

export declare function snowflakeToDate(id: string | bigint | number): Date | null;
export declare function dateToSnowflake(date: Date | string | number): string;

export interface PostRef { id: string; username: string | null; url: string }
export declare function parsePostUrl(input: string): PostRef | null;
export declare function parseUsername(input: string): string | null;

export interface IntentOptions { text?: string; url?: string; via?: string; hashtags?: string | string[] }
export declare function intentUrl(options?: IntentOptions): string;

export declare function weightedLength(text: string): number;
export declare function remaining(text: string, limit?: number): number;
export declare function isValidLength(text: string, limit?: number): boolean;

export interface SplitOptions { limit?: number; numbering?: 'slash' | 'paren' | 'open' | 'none'; position?: 'start' | 'end' }
export declare function splitThread(text: string, options?: SplitOptions): string[];

export declare function extractUrls(text: string): string[];
export declare function extractMentions(text: string): string[];
export declare function extractHashtags(text: string): string[];

export interface EngagementInput { likes?: number; reposts?: number; replies?: number; quotes?: number; bookmarks?: number; impressions?: number; followers?: number }
export declare function engagementRate(input?: EngagementInput): number | null;
