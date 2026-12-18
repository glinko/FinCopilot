export interface paths {
    "/api/auth/callback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Callback */
        get: operations["oidc_callback"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/entry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Browser Entry */
        get: operations["browser_authentication_entry"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Login */
        get: operations["oidc_login"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Logout */
        post: operations["browser_logout"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/session": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Browser Session */
        get: operations["browser_session"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/tenant": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Select Tenant */
        post: operations["select_browser_tenant"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/account-discovery/{attempt_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Discover */
        post: operations["discover_verified_accounts"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/accounts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Accounts */
        get: operations["list_financial_accounts"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/accounts/{account_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Account */
        get: operations["get_financial_account"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/accounts/{account_id}/balances": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Balances */
        get: operations["list_balance_observations"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/accounts/{account_id}/designation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current */
        get: operations["read_account_designation"];
        put?: never;
        /** Designate */
        post: operations["designate_account_usage"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/balances": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Balances */
        post: operations["read_owner_balances"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/cashflow": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cashflow */
        post: operations["read_owner_cashflow"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/evidence/metric": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Metric Evidence */
        post: operations["read_owner_metric_evidence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/evidence/page": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Evidence Page */
        post: operations["page_owner_analytics_evidence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/evidence/resolve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Evidence Resolve */
        post: operations["resolve_owner_analytics_evidence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/dismiss": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insights Dismiss */
        post: operations["dismiss_owner_insight"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/feedback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insights Feedback */
        post: operations["feedback_owner_insight"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insight History */
        post: operations["history_owner_insight"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/page": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insights Page */
        post: operations["page_owner_insights"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insights Read */
        post: operations["read_owner_insight"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/insights/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Insights Refresh */
        post: operations["refresh_owner_insights"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/liquidity": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cash Available */
        post: operations["read_owner_liquidity"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/occurrences/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Read Occurrence */
        post: operations["read_owner_occurrence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/occurrences/settle": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Settle Occurrence */
        post: operations["settle_owner_occurrence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/occurrences/write": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Write Occurrence */
        post: operations["write_owner_occurrence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/calendar": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Calendar */
        post: operations["read_owner_planning_calendar"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Plan History */
        post: operations["history_owner_plan"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/list": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** List Plans */
        post: operations["list_owner_plans"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/prepare": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Prepare Plan */
        post: operations["prepare_owner_plan"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Read Plan */
        post: operations["read_owner_plan"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/plans/write": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Write Plan */
        post: operations["write_owner_plan"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/readiness": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Readiness */
        post: operations["read_owner_readiness"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/recurring/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recurring History */
        post: operations["history_owner_recurring"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/recurring/page": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recurring Page */
        post: operations["page_owner_recurring"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/recurring/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recurring Read */
        post: operations["read_owner_recurring"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/recurring/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recurring Refresh */
        post: operations["refresh_owner_recurring"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/recurring/review": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recurring Review */
        post: operations["review_owner_recurring"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/relationships/page": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Page */
        post: operations["page_owner_relationships"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/relationships/prepare": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Prepare */
        post: operations["prepare_owner_relationship"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/relationships/propose": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Propose */
        post: operations["propose_owner_relationship"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/relationships/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Read */
        post: operations["read_owner_relationship"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/relationships/review": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Review */
        post: operations["review_owner_relationship"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/spending": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Spending */
        post: operations["read_owner_spending"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/owner/trends": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Trends */
        post: operations["read_owner_trends"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/recipient/evidence/page": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Evidence Page */
        post: operations["page_recipient_analytics_evidence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/recipient/evidence/resolve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Evidence Resolve */
        post: operations["resolve_recipient_analytics_evidence"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/analytics/recipient/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Summary */
        post: operations["read_recipient_analytics_summary"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/business-projections": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Listing */
        get: operations["list_visible_business_projections"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/business-projections/{projection_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Reading */
        get: operations["read_visible_business_projection"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Connections */
        get: operations["list_source_lifecycles"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current */
        get: operations["read_source_lifecycle"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Check */
        post: operations["check_mock_connection"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/disconnect": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Disconnect */
        post: operations["disconnect_local_source"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Refresh */
        post: operations["request_source_refresh"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/repair": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Repair */
        post: operations["launch_scoped_source_repair"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/repair/{attempt_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cancel */
        post: operations["cancel_source_repair"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connections/{connection_id}/repair/{attempt_id}/complete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Finish */
        post: operations["verify_source_repair"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Start */
        post: operations["start_synthetic_connector"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/{attempt_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cancel */
        post: operations["cancel_connector_attempt"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/{attempt_id}/complete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Complete */
        post: operations["verify_connector_callback"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/{attempt_id}/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Status */
        post: operations["read_scoped_connector_attempt"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/quiltt": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Availability */
        get: operations["sandbox_connector_availability"];
        put?: never;
        /** Start */
        post: operations["launch_quiltt_sandbox_connector"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/quiltt/{attempt_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Cancel */
        post: operations["cancel_quiltt_sandbox_connector"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/quiltt/{attempt_id}/complete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Complete */
        post: operations["verify_quiltt_sandbox_connector"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/connectors/quiltt/{attempt_id}/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Status */
        post: operations["quiltt_sandbox_connector_status"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/consents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Listing */
        get: operations["list_scoped_consents"];
        put?: never;
        /** Granting */
        post: operations["grant_scoped_consent"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/consents/{consent_id}/revoke": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Revoking */
        post: operations["revoke_scoped_consent"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/customer-enrollment/documents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Documents */
        get: operations["read_customer_enrollment_documents"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/customer-enrollment/join": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Join */
        post: operations["join_customer_tenant"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/customer-enrollment/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Status */
        get: operations["read_customer_enrollment_status"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dashboard-presets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read */
        get: operations["read_dashboard_presets"];
        put?: never;
        /** Change */
        post: operations["change_dashboard_presets"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dashboard-presets/navigation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Navigation */
        get: operations["read_dashboard_navigation"];
        put?: never;
        /** Save Navigation */
        post: operations["save_dashboard_navigation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/demo/activate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Activation */
        post: operations["activate_synthetic_demo"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/demo/current": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current */
        get: operations["get_current_synthetic_demo"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/demo/profiles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Profiles */
        get: operations["list_synthetic_demo_profiles"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/demo/reset": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Resetting */
        post: operations["reset_synthetic_demo"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/categories": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Categories */
        get: operations["financial_category_catalogue"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/data-quality": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Quality */
        get: operations["evaluate_local_data_quality"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/transactions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Transactions */
        get: operations["browse_local_transactions"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/transactions/{identity}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Transaction */
        get: operations["read_local_transaction"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/transactions/{identity}/category": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Confirm Category */
        post: operations["confirm_stable_category"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/transactions/{identity}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Bank History */
        get: operations["read_local_bank_history"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/financial/transactions/{identity}/purpose": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Confirm Purpose */
        post: operations["confirm_transaction_purpose"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/manual/accounts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Account */
        post: operations["create_manual_account"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/manual/csv/confirm": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Confirm */
        post: operations["confirm_manual_csv"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/manual/csv/preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Preview */
        post: operations["preview_manual_csv"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/meta": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Metadata */
        get: operations["api_metadata"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/operations/incidents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read */
        get: operations["read_incident_queue"];
        put?: never;
        /** Change */
        post: operations["change_incident"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/operations/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Status */
        get: operations["read_technical_status"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/operations/tenant": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Technical Tenant
         * @description Expose lifecycle availability only to a separately authorized operator.
         */
        get: operations["read_technical_tenant"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/operations/tenants/{tenant_id}/statistics": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Tenant Statistics */
        get: operations["read_tenant_statistics"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization-activity": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Activity */
        get: operations["read_organization_activity"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization-invitations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Listing */
        get: operations["list_organization_invitations"];
        put?: never;
        /** Manage */
        post: operations["manage_organization_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization-invitations/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Accept */
        post: operations["accept_organization_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization-invitations/inbox": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Inbox */
        get: operations["organization_invitation_inbox"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization-settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read */
        get: operations["read_organization_settings"];
        put?: never;
        /** Change */
        post: operations["change_organization_settings"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/bootstrap": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Inbox */
        get: operations["first_admin_inbox"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/bootstrap/{invitation_id}/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Accept */
        post: operations["accept_first_admin_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/context": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Context */
        get: operations["get_management_context"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Preferences */
        get: operations["read_platform_preferences"];
        put?: never;
        /** Save */
        post: operations["save_platform_preferences"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Tenants */
        get: operations["list_platform_tenants"];
        put?: never;
        /** Create */
        post: operations["create_platform_tenant"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Detail */
        get: operations["read_platform_tenant"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/bootstrap": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Issue */
        post: operations["issue_first_admin_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/bootstrap/revoke": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Revoke */
        post: operations["revoke_first_admin_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/brand-publications": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Write */
        post: operations["publish_tenant_brand"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/brand-publications/current": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current */
        get: operations["read_current_brand_publication"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/configuration": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read */
        get: operations["read_tenant_configuration"];
        put?: never;
        /** Write */
        post: operations["change_tenant_configuration"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform-management/tenants/{tenant_id}/lifecycle": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Change */
        post: operations["change_platform_tenant_lifecycle"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Projects */
        get: operations["portal_projects"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/attachments/{attachment}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Download */
        get: operations["portal_attachment_download"];
        put?: never;
        post?: never;
        /** Delete Attachment */
        delete: operations["portal_attachment_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/feedback-export": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Feedback Export */
        get: operations["portal_feedback_export"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/members": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Members */
        get: operations["portal_members"];
        put?: never;
        /** Membership Change */
        post: operations["portal_membership_change"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/notes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Notes */
        get: operations["portal_notes"];
        put?: never;
        /** Add Note */
        post: operations["portal_note_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/notes/{note}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Redact Note */
        delete: operations["portal_note_delete"];
        options?: never;
        head?: never;
        /** Edit Note */
        patch: operations["portal_note_edit"];
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/notes/{note}/attachments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Attachments */
        get: operations["portal_attachment_list"];
        put?: never;
        /** Upload */
        post: operations["portal_attachment_upload"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/notes/{note}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** History */
        get: operations["portal_note_history"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/portal/projects/{project}/progress": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Progress */
        get: operations["portal_progress"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/action": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Action */
        get: operations["current_privacy_action"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/authorize": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Authorize */
        post: operations["authorize_privacy_action"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/jobs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Listing */
        get: operations["list_privacy_jobs"];
        put?: never;
        /** Submitting */
        post: operations["request_privacy_job"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/jobs/{job_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Reading */
        get: operations["read_privacy_job"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/jobs/{job_id}/dispatch": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Retry Delivery */
        post: operations["retry_privacy_job_delivery"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/privacy/jobs/{job_id}/download": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Downloading */
        get: operations["download_privacy_export"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/public/tenants/{slug}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Entry */
        get: operations["read_published_tenant_entry"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/accounts/query": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Accounts */
        post: operations["query_staff_analysis_accounts"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/agreement": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Agreement */
        post: operations["decide_sandbox_staff_analysis_agreement"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/audit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Audit */
        get: operations["read_own_staff_analysis_audit"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/authority": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current Authority */
        get: operations["read_own_staff_analysis_authority"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/delegations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Delegation */
        post: operations["decide_sandbox_staff_analysis_delegation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/document": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Document */
        get: operations["read_sandbox_staff_analysis_document"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/source-rights": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Source Rights */
        post: operations["decide_sandbox_staff_analysis_source_rights"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/staff-analysis/transactions/query": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Transactions */
        post: operations["query_staff_analysis_transactions"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/summary/cash": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Cash Summary */
        get: operations["get_cash_summary"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Tenants */
        get: operations["list_eligible_tenants"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Invitation */
        post: operations["issue_customer_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations/{invitation_id}/revoke": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Revoke Invitation */
        post: operations["revoke_customer_invitation"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Requests */
        get: operations["list_customer_enrollment_requests"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Review */
        post: operations["review_customer_enrollment_request"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/members": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Members */
        get: operations["list_tenant_members"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/members/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Member */
        get: operations["get_tenant_member"];
        put?: never;
        /** Update Member */
        post: operations["update_tenant_member"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/members/audit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Audit */
        get: operations["list_tenant_member_changes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/tenants/{tenant_id}/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Configuration */
        get: operations["get_tenant_configuration"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/transactions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Transactions */
        get: operations["list_financial_transactions"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/transactions/{transaction_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Transaction */
        get: operations["get_financial_transaction"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/transactions/{transaction_id}/allocations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Finalize */
        post: operations["finalize_transaction_allocations"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/transactions/{transaction_id}/classification": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Classify */
        post: operations["classify_transaction"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Current User */
        get: operations["current_user"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/users/me/presentation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read */
        get: operations["get_presentation_preference"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Write */
        patch: operations["set_presentation_preference"];
        trace?: never;
    };
    "/api/v1/workspaces": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Listing */
        get: operations["list_workspaces"];
        put?: never;
        /** Creation */
        post: operations["create_workspace"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/workspaces/{workspace_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Details */
        get: operations["get_workspace"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Settings */
        patch: operations["patch_workspace"];
        trace?: never;
    };
    "/api/v1/workspaces/pair": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Creation Pair */
        post: operations["create_workspace_pair"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/workspaces/scope": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Scope */
        get: operations["resolve_workspace_scope"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/ready": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Ready */
        get: operations["readiness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/webhooks/v1/quiltt/{endpoint_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Quiltt Webhook
         * @description Default-off Quiltt subscription receiver. Verify unchanged raw bytes before parsing; acknowledge only a committed scoped notification batch. No browser/OIDC financial authorization.
         */
        post: operations["quiltt_webhook_webhooks_v1_quiltt__endpoint_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** AcceptedOrganization */
        AcceptedOrganization: {
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** AcceptOrganizationInvitation */
        AcceptOrganizationInvitation: {
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Token
             * Format: password
             */
            token: string;
        };
        /** AccountBalanceResultView */
        AccountBalanceResultView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Account Type */
            account_type: string;
            closing: components["schemas"]["BalanceObservationView"] | null;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** History */
            history: components["schemas"]["BalanceObservationView"][];
            /** History Truncated */
            history_truncated: boolean;
            latest: components["schemas"]["BalanceObservationView"] | null;
            observed_delta: components["schemas"]["MoneyValue"] | null;
            opening: components["schemas"]["BalanceObservationView"] | null;
            /** Warnings */
            warnings: string[];
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** AccountEvidence */
        AccountEvidence: {
            /**
             * Available Cash Present
             * @default false
             */
            available_cash_present: boolean;
            /** Balance As Of */
            balance_as_of?: string | null;
            /**
             * Balance Kind
             * @default other
             * @enum {string}
             */
            balance_kind: "cash" | "debt" | "other";
            /**
             * Balance Present
             * @default false
             */
            balance_present: boolean;
            /**
             * Balance Time Trusted
             * @default false
             */
            balance_time_trusted: boolean;
            /**
             * Connection State
             * @default unknown
             */
            connection_state: string;
            /** Currency */
            currency: string;
            /** Exponent */
            exponent: number;
            /** History End */
            history_end?: string | null;
            /**
             * History Generation Verified
             * @default false
             */
            history_generation_verified: boolean;
            /** History Start */
            history_start?: string | null;
            /**
             * History Status
             * @default unknown
             * @enum {string}
             */
            history_status: "complete" | "partial" | "unknown";
            /** Last Transaction Date */
            last_transaction_date?: string | null;
            /** Local Ingestion At */
            local_ingestion_at?: string | null;
            /** Source Synced At */
            source_synced_at?: string | null;
        };
        /** AccountObservation */
        AccountObservation: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Background Sync State */
            background_sync_state: string;
            evidence: components["schemas"]["AccountEvidence"];
            /** Last Enrichment Observed At In Sample */
            last_enrichment_observed_at_in_sample: string | null;
            /** Last Enrichment Received At In Sample */
            last_enrichment_received_at_in_sample: string | null;
        };
        /** AccountView */
        AccountView: {
            /** Account Type */
            account_type: string;
            /**
             * Connection Id
             * Format: uuid
             */
            connection_id: string;
            /** Currency */
            currency: string;
            /** Currency Exponent */
            currency_exponent: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Ownership */
            ownership: string;
            /**
             * Provider
             * @default mock
             * @enum {string}
             */
            provider: "mock" | "quiltt" | "manual";
            /**
             * Source Workspace Id
             * Format: uuid
             */
            source_workspace_id: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Usage */
            usage: string;
        };
        /** ActiveTenant */
        ActiveTenant: {
            /** Membership Version */
            membership_version: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Tenant Version */
            tenant_version: number;
        };
        /** AgreementDecision */
        AgreementDecision: {
            /**
             * Action
             * @enum {string}
             */
            action: "accept" | "refuse" | "withdraw";
            /** Document Digest */
            document_digest: string;
            /** Document Id */
            document_id: string;
            /** Document Version */
            document_version: number;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Expected Revision */
            expected_revision: number;
            /** Fields */
            fields: string[];
            /**
             * Later Sources
             * @default false
             */
            later_sources: boolean;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Start
             * Format: date
             */
            start: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** AgreementState */
        AgreementState: {
            /** Account Ids */
            account_ids: string[];
            /**
             * Customer Id
             * Format: uuid
             */
            customer_id: string;
            /** Document Digest */
            document_digest: string;
            /** Document Id */
            document_id: string;
            /** Document Version */
            document_version: number;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Fields */
            fields: string[];
            /** Later Sources */
            later_sources: boolean;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Revision */
            revision: number;
            /**
             * Start
             * Format: date
             */
            start: string;
            /**
             * State
             * @enum {string}
             */
            state: "accepted" | "refused" | "withdrawn" | "quarantined";
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** AllocationEntry */
        AllocationEntry: {
            amount: components["schemas"]["MoneyValue"];
            /**
             * Purpose
             * @default unknown
             * @enum {string}
             */
            purpose: "personal" | "business" | "unknown";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** AllocationView */
        AllocationView: {
            /** Entries */
            entries: components["schemas"]["AllocationEntry"][];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Revision */
            revision: number;
            /** Source Revision */
            source_revision: number;
        };
        /** AllocationWrite */
        AllocationWrite: {
            /** Allocation Revision */
            allocation_revision: number;
            /** Entries */
            entries: components["schemas"]["AllocationEntry"][];
            /** Source Revision */
            source_revision: number;
        };
        /** AmountInput */
        AmountInput: {
            maximum: components["schemas"]["MoneyInput"];
            minimum: components["schemas"]["MoneyInput"];
        };
        /** AnalyticsQuery */
        AnalyticsQuery: {
            /** Account Ids */
            account_ids?: string[] | null;
            /**
             * Basis
             * @default account_activity
             * @enum {string}
             */
            basis: "account_activity" | "economic_purpose" | "cash_movement";
            /** Currency */
            currency?: ("USD" | "EUR") | null;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Include Pending
             * @default false
             */
            include_pending: boolean;
            /**
             * Start
             * Format: date
             */
            start: string;
            /**
             * View
             * @enum {string}
             */
            view: "personal" | "household" | "business" | "unified";
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** ApiMetadata */
        ApiMetadata: {
            /**
             * Api Version
             * @default v1
             * @constant
             */
            api_version: "v1";
            /**
             * Capabilities
             * @default [
             *       "foundation"
             *     ]
             */
            capabilities: "foundation"[];
        };
        /** Attempt */
        Attempt: {
            /** Accounts */
            accounts: components["schemas"]["VerifiedAccount"][];
            /** Connection Hint */
            connection_hint: string | null;
            /**
             * Environment
             * @constant
             */
            environment: "synthetic";
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Issuer
             * @constant
             */
            issuer: "mock";
            /**
             * State
             * @enum {string}
             */
            state: "open" | "verified" | "cancelled";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** AttemptProof */
        AttemptProof: {
            /** Nonce */
            nonce: string;
        };
        /** AuthorizationRedirect */
        AuthorizationRedirect: {
            /** Authorization Url */
            authorization_url: string;
        };
        /** AuthorizeAction */
        AuthorizeAction: {
            /**
             * Confirmed
             * @constant
             */
            confirmed: true;
            /**
             * Kind
             * @enum {string}
             */
            kind: "export" | "delete";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Scope */
            scope: components["schemas"]["WorkspacePrivacyScope"] | components["schemas"]["ProjectionPrivacyScope"];
        };
        /** BalanceGroupView */
        BalanceGroupView: {
            /** Account Ids */
            account_ids: string[];
            cash_available: components["schemas"]["BalanceMetricView"];
            cash_current: components["schemas"]["BalanceMetricView"];
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            debt_overpayment: components["schemas"]["MoneyValue"] | null;
            liabilities: components["schemas"]["BalanceMetricView"];
            net_position: components["schemas"]["BalanceMetricView"];
            /** Warnings */
            warnings: string[];
            /** Workspace Id */
            workspace_id: string | null;
        };
        /** BalanceMetricView */
        BalanceMetricView: {
            complete: components["schemas"]["MoneyValue"] | null;
            /** Eligible Accounts */
            eligible_accounts: number;
            /** Known Accounts */
            known_accounts: number;
            /** Metric Id */
            metric_id: string;
            /** Missing Account Ids */
            missing_account_ids: string[];
            /** Missing Requirements */
            missing_requirements: string[];
            /** Observation Ids */
            observation_ids: string[];
            observed: components["schemas"]["MoneyValue"] | null;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "ready_with_warnings" | "not_ready" | "unknown";
            /** Warnings */
            warnings: string[];
        };
        /** BalanceObservationView */
        BalanceObservationView: {
            available: components["schemas"]["MoneyValue"] | null;
            current: components["schemas"]["MoneyValue"] | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Observed At */
            observed_at: string | null;
            /** Origin */
            origin: ("provider_record_instant" | "mock_balance_observation_v1") | null;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Rule Version */
            rule_version: "balance-v1" | null;
            /** Source Key */
            source_key: string | null;
        };
        /** BalanceReportView */
        BalanceReportView: {
            /** Accounts */
            accounts: components["schemas"]["AccountBalanceResultView"][];
            /** Groups */
            groups: components["schemas"]["BalanceGroupView"][];
            request: components["schemas"]["BalanceRequestView"];
            /** Rule Version */
            rule_version: string;
            /** Workspace Groups */
            workspace_groups: components["schemas"]["BalanceGroupView"][];
        };
        /** BalanceRequestView */
        BalanceRequestView: {
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** History End Exclusive */
            history_end_exclusive: string | null;
            /** History Start */
            history_start: string | null;
        };
        /** BalanceResponse */
        BalanceResponse: {
            /** Accounts Truncated */
            accounts_truncated: boolean;
            /** Authority Revision */
            authority_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Reconciliation */
            reconciliation: components["schemas"]["SnapshotReconciliationView"][];
            report: components["schemas"]["BalanceReportView"];
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
        };
        /** BalanceView */
        BalanceView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            available: components["schemas"]["MoneyValue"] | null;
            available_credit: components["schemas"]["MoneyValue"] | null;
            /**
             * Balance Kind
             * @enum {string}
             */
            balance_kind: "cash" | "debt" | "other";
            /** Binding Id */
            binding_id?: string | null;
            credit_limit: components["schemas"]["MoneyValue"] | null;
            current: components["schemas"]["MoneyValue"] | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Observed At */
            observed_at: string | null;
            /** Provider Source */
            provider_source?: string | null;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Retrieved At */
            retrieved_at?: string | null;
            /** Rule Version */
            rule_version?: string | null;
            /** Source Account Id */
            source_account_id?: string | null;
            /**
             * Source Current
             * @default true
             */
            source_current: boolean;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Timestamp Precision
             * @default unknown
             * @enum {string}
             */
            timestamp_precision: "instant" | "unknown";
            /**
             * Timestamp Source
             * @default unknown
             * @enum {string}
             */
            timestamp_source: "provider_record" | "unknown";
        };
        /** BrandPublish */
        BrandPublish: {
            /** Expected Revision */
            expected_revision: number;
            payload: components["schemas"]["PublicBrandPayload"];
            /** Published */
            published: boolean;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** BrandSettings */
        BrandSettings: {
            /** Accent Color */
            accent_color: string;
            /** Canvas Color */
            canvas_color: string;
            /** Display Name */
            display_name: string;
            /** Logo Asset */
            logo_asset: "orbit" | null;
            /** Text Color */
            text_color: string;
        };
        /** BrowserEntry */
        BrowserEntry: {
            brand: components["schemas"]["PublicBrandView"];
            /** Contact Verified */
            contact_verified: boolean;
            /** Session Generation */
            session_generation: string;
            tenant: components["schemas"]["ActiveTenant"] | null;
        };
        /** BrowserSession */
        BrowserSession: {
            active_tenant: components["schemas"]["ActiveTenant"] | null;
            /** Csrf Token */
            csrf_token: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /** Session Generation */
            session_generation: string;
            user: components["schemas"]["Principal"];
        };
        /** BusinessEntity */
        BusinessEntity: {
            /**
             * Entity Type
             * @default unknown
             * @enum {string}
             */
            entity_type: "unknown" | "sole_proprietorship" | "llc" | "corporation" | "partnership" | "other";
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Legal Name */
            legal_name?: string | null;
            /**
             * Verification Status
             * @default unverified
             * @constant
             */
            verification_status: "unverified";
        };
        /** BusinessInput */
        BusinessInput: {
            /**
             * Entity Type
             * @default unknown
             * @enum {string}
             */
            entity_type: "unknown" | "sole_proprietorship" | "llc" | "corporation" | "partnership" | "other";
            /** Legal Name */
            legal_name?: string | null;
        };
        /** BusinessPatch */
        BusinessPatch: {
            /** Entity Type */
            entity_type?: ("unknown" | "sole_proprietorship" | "llc" | "corporation" | "partnership" | "other") | null;
            /** Legal Name */
            legal_name?: string | null;
        };
        /** BusinessProjection */
        BusinessProjection: {
            /** Amount Minor */
            amount_minor: string;
            /**
             * Business Id
             * Format: uuid
             */
            business_id: string;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /**
             * Date
             * Format: date
             */
            date: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Merchant */
            merchant: string | null;
            /**
             * Purpose
             * @constant
             */
            purpose: "business";
        };
        /** BusinessProjectionPage */
        BusinessProjectionPage: {
            /** Items */
            items: components["schemas"]["BusinessProjection"][];
            /** Next Offset */
            next_offset: number | null;
        };
        /** CalendarEntryView */
        CalendarEntryView: {
            occurrence: components["schemas"]["PreparedOccurrence"];
            /**
             * Presentation
             * @enum {string}
             */
            presentation: "confirmed_upcoming" | "overdue_unmatched" | "matched_pending" | "settled" | "needs_review";
        };
        /** Callback */
        Callback: {
            /** Connection Id */
            connection_id: string;
            /**
             * Issuer
             * @constant
             */
            issuer: "mock";
            /** Nonce */
            nonce: string;
        };
        /** CapturedOrganizationInvitation */
        CapturedOrganizationInvitation: {
            /** Display Name */
            display_name: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Token */
            token: string;
        };
        /** CashBucketView */
        CashBucketView: {
            /** Account Id */
            account_id: string | null;
            /** End Exclusive */
            end_exclusive: string | null;
            financing_inflows: components["schemas"]["MoneyValue"];
            financing_outflows: components["schemas"]["MoneyValue"];
            inflows: components["schemas"]["MoneyValue"];
            /** Key */
            key: string;
            net: components["schemas"]["MoneyValue"];
            outflows: components["schemas"]["MoneyValue"];
            /** Start */
            start: string | null;
            /** Transaction Count */
            transaction_count: number;
            /** Transaction Ids */
            transaction_ids: string[];
            /** Workspace Id */
            workspace_id: string | null;
        };
        /** CashflowReportView */
        CashflowReportView: {
            /** Groups */
            groups: components["schemas"]["CashGroupView"][];
            request: components["schemas"]["CashRequestView"];
            /** Rule Version */
            rule_version: string;
        };
        /** CashflowResponse */
        CashflowResponse: {
            /** Authority Revision */
            authority_revision: string;
            cash: components["schemas"]["CashflowReportView"];
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            income: components["schemas"]["IncomeReportView"];
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
            /** Source Revision */
            source_revision: string;
        };
        /** CashGroupView */
        CashGroupView: {
            /** Accounts */
            accounts: components["schemas"]["CashBucketView"][];
            /** Cross Context Legs */
            cross_context_legs: components["schemas"]["CrossContextLegView"][];
            cross_context_transfers: components["schemas"]["MetricValueView"];
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            financing_inflows: components["schemas"]["MetricValueView"];
            financing_outflows: components["schemas"]["MetricValueView"];
            inflows: components["schemas"]["MetricValueView"];
            /** Missing Requirements */
            missing_requirements: string[];
            net: components["schemas"]["MetricValueView"];
            outflows: components["schemas"]["MetricValueView"];
            pending: components["schemas"]["DirectionalActivityView"] | null;
            /** Periods */
            periods: components["schemas"]["CashBucketView"][];
            transfer_activity: components["schemas"]["DirectionalActivityView"] | null;
            unresolved: components["schemas"]["DirectionalActivityView"] | null;
            /** Warnings */
            warnings: string[];
            /** Workspaces */
            workspaces: components["schemas"]["CashBucketView"][];
        };
        /** CashPathView */
        CashPathView: {
            daily_allowance: components["schemas"]["MoneyValue"];
            ending_cash: components["schemas"]["MoneyValue"];
            estimate: components["schemas"]["MoneyValue"];
            /** Income Assumptions */
            income_assumptions: [
                string,
                string,
                components["schemas"]["MoneyValue"]
            ][];
            minimum_cash: components["schemas"]["MoneyValue"];
            minimum_headroom: components["schemas"]["MoneyValue"];
            /**
             * Minimum Headroom Date
             * Format: date
             */
            minimum_headroom_date: string;
            nominal_cash_shortfall: components["schemas"]["MoneyValue"];
            reserve_shortfall: components["schemas"]["MoneyValue"];
        };
        /** CashRequestView */
        CashRequestView: {
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Period
             * @enum {string}
             */
            period: "day" | "week" | "month";
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** CashSummary */
        CashSummary: {
            /** Groups */
            groups: components["schemas"]["CashSummaryGroup"][];
            /**
             * Mode
             * @enum {string}
             */
            mode: "workspace" | "unified";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** CashSummaryGroup */
        CashSummaryGroup: {
            /** Account Count */
            account_count: number;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** Known Current Minor */
            known_current_minor: string | null;
            /** Observation Complete */
            observation_complete: boolean;
            /** Oldest Observed At */
            oldest_observed_at: string | null;
            /**
             * Ownership
             * @enum {string}
             */
            ownership: "individual" | "joint" | "business" | "unknown";
            /** Valued Account Count */
            valued_account_count: number;
        };
        /** CategoryCatalogue */
        CategoryCatalogue: {
            /** Categories */
            categories: components["schemas"]["CategoryOption"][];
            /** Version */
            version: number;
        };
        /** CategoryConfirmation */
        CategoryConfirmation: {
            /** Category Code */
            category_code: string;
            /** Category Revision */
            category_revision: number;
            /** Classification Revision */
            classification_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Source Revision */
            source_revision: number;
        };
        /** CategoryOption */
        CategoryOption: {
            /** Code */
            code: string;
            /** Label */
            label: string;
            /** Parent */
            parent: string | null;
        };
        /** CategoryView */
        CategoryView: {
            /** Code */
            code: string;
            /** Confirmed */
            confirmed: boolean;
            /** Label */
            label: string;
            /** Needs Review */
            needs_review: boolean;
            /** Reason */
            reason: string | null;
            /** Source */
            source: string;
            /** Source Alignment */
            source_alignment: string;
            /** State */
            state: string;
        };
        /** ChangeOrganizationInvitation */
        ChangeOrganizationInvitation: {
            /**
             * Action
             * @enum {string}
             */
            action: "resend" | "cancel";
            /** Expected Revision */
            expected_revision: number;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** ClassificationView */
        ClassificationView: {
            /** Category */
            category: string | null;
            /** Confidence */
            confidence: string | null;
            /**
             * Economic Type
             * @enum {string}
             */
            economic_type: "income" | "expense" | "transfer" | "refund" | "financing" | "credit_card_repayment" | "owner_related" | "unknown";
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Model Version */
            model_version: string | null;
            /** Provenance */
            provenance: string;
            /**
             * Purpose
             * @enum {string}
             */
            purpose: "personal" | "business" | "mixed" | "transfer" | "unknown";
            /** Review Status */
            review_status: string;
            /** Revision */
            revision: number;
            /** Source Revision */
            source_revision: number;
            /**
             * Tax Review Status
             * @enum {string}
             */
            tax_review_status: "not_reviewed" | "candidate" | "excluded" | "professional_review_needed";
        };
        /** ClassificationWrite */
        ClassificationWrite: {
            /** Category */
            category?: string | null;
            /** Classification Revision */
            classification_revision: number;
            /**
             * Economic Type
             * @default unknown
             * @enum {string}
             */
            economic_type: "income" | "expense" | "transfer" | "refund" | "financing" | "credit_card_repayment" | "owner_related" | "unknown";
            /**
             * Purpose
             * @default unknown
             * @enum {string}
             */
            purpose: "personal" | "business" | "mixed" | "transfer" | "unknown";
            /** Source Revision */
            source_revision: number;
            /**
             * Tax Review Status
             * @default not_reviewed
             * @enum {string}
             */
            tax_review_status: "not_reviewed" | "candidate" | "excluded" | "professional_review_needed";
        };
        /** ConfigurationChange */
        ConfigurationChange: {
            /**
             * Action
             * @enum {string}
             */
            action: "save" | "preview" | "publish" | "restore";
            /** Draft Revision */
            draft_revision: number;
            /** Expected Revision */
            expected_revision: number;
            /** Proof */
            proof: string;
            /**
             * Reason
             * @enum {string}
             */
            reason: "branding" | "policy" | "recovery";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Restore Revision */
            restore_revision?: number | null;
            snapshot?: components["schemas"]["ConfigurationSnapshot"] | null;
            /** Tenant Revision */
            tenant_revision: number;
        };
        /** ConfigurationPublication */
        ConfigurationPublication: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /** Published */
            published: boolean;
            /**
             * Reason
             * @enum {string}
             */
            reason: "branding" | "policy" | "recovery" | "legacy" | "withdrawn";
            /** Revision */
            revision: number;
            snapshot: components["schemas"]["ConfigurationSnapshot"];
        };
        /** ConfigurationResult */
        ConfigurationResult: {
            /** Draft Revision */
            draft_revision: number;
            /** Expires At */
            expires_at: string | null;
            preview: components["schemas"]["ConfigurationSnapshot"] | null;
            /** Revision */
            revision: number;
        };
        /** ConfigurationSnapshot */
        ConfigurationSnapshot: {
            brand: components["schemas"]["PublicBrandPayload"];
            capabilities: components["schemas"]["TenantCapabilities"];
        };
        /** Consent */
        Consent: {
            /**
             * Granted At
             * Format: date-time
             */
            granted_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Policy Version */
            policy_version: string;
            /**
             * Purpose
             * @enum {string}
             */
            purpose: "financial_data" | "synthetic_demo";
            /** Revision */
            revision: number;
            /** Revoked At */
            revoked_at: string | null;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** ConsentGrant */
        ConsentGrant: {
            /**
             * Policy Version
             * @constant
             */
            policy_version: "phase0-synthetic-v1";
            /**
             * Purpose
             * @enum {string}
             */
            purpose: "financial_data" | "synthetic_demo";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** ConsentList */
        ConsentList: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["Consent"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** ContributorView */
        ContributorView: {
            change: components["schemas"]["MetricComparisonView"];
            /**
             * Dimension
             * @enum {string}
             */
            dimension: "merchant" | "category" | "subcategory";
            /** Key */
            key: string;
        };
        /** CoverageInput */
        CoverageInput: {
            /** Accounts */
            accounts: boolean | null;
            /** Essential Spending */
            essential_spending: boolean | null;
            /** Obligations */
            obligations: boolean | null;
        };
        /** CrossContextLegView */
        CrossContextLegView: {
            amount: components["schemas"]["MoneyValue"];
            /**
             * Posting Id
             * Format: uuid
             */
            posting_id: string;
            /**
             * Relationship Source Id
             * Format: uuid
             */
            relationship_source_id: string;
            /**
             * Relationship Target Id
             * Format: uuid
             */
            relationship_target_id: string;
            /**
             * Source Workspace Id
             * Format: uuid
             */
            source_workspace_id: string;
            /**
             * Target Workspace Id
             * Format: uuid
             */
            target_workspace_id: string;
        };
        /** CsvConfirmRequest */
        CsvConfirmRequest: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Acknowledged Rows */
            acknowledged_rows?: number[];
            /** Confirmed */
            confirmed: boolean;
            /** Csv Text */
            csv_text: string;
            mapping: components["schemas"]["CsvMapping"];
            /** Preview Digest */
            preview_digest: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** CsvImportReceipt */
        CsvImportReceipt: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Created */
            created: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Source Kind
             * @default manual_csv
             * @constant
             */
            source_kind: "manual_csv";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Transactions */
            transactions: string[];
            /** Unchanged */
            unchanged: number;
        };
        /** CsvIssue */
        CsvIssue: {
            /**
             * Reason
             * @enum {string}
             */
            reason: "file_limit" | "invalid_csv" | "invalid_header" | "sensitive_field" | "mapping_missing" | "invalid_row" | "invalid_date" | "invalid_amount" | "invalid_currency" | "invalid_text" | "invalid_source_id" | "source_id_conflict";
            /** Row */
            row: number | null;
        };
        /** CsvMapping */
        CsvMapping: {
            /** Amount Column */
            amount_column: string;
            /** Currency Column */
            currency_column?: string | null;
            /** Date Column */
            date_column: string;
            /**
             * Date Format
             * @default %Y-%m-%d
             * @enum {string}
             */
            date_format: "%Y-%m-%d" | "%m/%d/%Y" | "%d/%m/%Y";
            /**
             * Decimal Separator
             * @default .
             * @enum {string}
             */
            decimal_separator: "." | ",";
            /**
             * Delimiter
             * @default ,
             * @enum {string}
             */
            delimiter: "," | ";" | "\t";
            /** Description Column */
            description_column: string;
            /**
             * Sign
             * @enum {string}
             */
            sign: "debit_negative" | "debit_positive";
            /** Source Id Column */
            source_id_column?: string | null;
        };
        /** CsvPreview */
        CsvPreview: {
            account: components["schemas"]["AccountView"];
            /** Digest */
            digest: string;
            /** Issues */
            issues: components["schemas"]["CsvIssue"][];
            /** Requires Acknowledgment */
            requires_acknowledgment: number[];
            /** Rows */
            rows: components["schemas"]["CsvPreviewRow"][];
            /**
             * Source Kind
             * @default manual_csv
             * @constant
             */
            source_kind: "manual_csv";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** CsvPreviewRequest */
        CsvPreviewRequest: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Csv Text */
            csv_text: string;
            mapping: components["schemas"]["CsvMapping"];
        };
        /** CsvPreviewRow */
        CsvPreviewRow: {
            /**
             * Already Imported
             * @default false
             */
            already_imported: boolean;
            /** Amount Minor */
            amount_minor: string;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Description */
            description: string;
            /** Has Source Id */
            has_source_id: boolean;
            /** Possible Duplicates */
            possible_duplicates?: string[];
            /**
             * Repeated In File
             * @default false
             */
            repeated_in_file: boolean;
            /** Row */
            row: number;
        };
        /** DashboardNavigation */
        DashboardNavigation: {
            /** Active Tool */
            active_tool: ("admin_dashboard" | "statistics_dashboard" | "account_dashboard" | "transaction_dashboard" | "members" | "dashboard_presets") | null;
            /** Expanded */
            expanded: ("tenant_admin" | "statistics_analyst" | "account_reviewer" | "transaction_analyst")[];
            /** Proof */
            proof: string;
            /** Revision */
            revision: number;
            /**
             * Schema Version
             * @constant
             */
            schema_version: 1;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Tools */
            tools: components["schemas"]["DashboardTool"][];
        };
        /** DashboardNavigationChange */
        DashboardNavigationChange: {
            /** Active Tool */
            active_tool: ("admin_dashboard" | "statistics_dashboard" | "account_dashboard" | "transaction_dashboard" | "members" | "dashboard_presets") | null;
            /** Expanded */
            expanded: ("tenant_admin" | "statistics_analyst" | "account_reviewer" | "transaction_analyst")[];
            /** Expected Revision */
            expected_revision: number;
            /** Proof */
            proof: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Schema Version
             * @constant
             */
            schema_version: 1;
        };
        /** DashboardPreset */
        DashboardPreset: {
            /**
             * Density
             * @enum {string}
             */
            density: "standard" | "compact";
            /**
             * Template
             * @enum {string}
             */
            template: "overview" | "cash_focus" | "review_focus" | "custom";
            /** Widgets */
            widgets: components["schemas"]["DashboardWidget"][];
        };
        /** DashboardPresetChange */
        DashboardPresetChange: {
            /**
             * Action
             * @enum {string}
             */
            action: "save" | "preview" | "publish" | "restore";
            /** Draft Revision */
            draft_revision: number;
            /** Expected Revision */
            expected_revision: number;
            preset?: components["schemas"]["DashboardPreset"] | null;
            /** Proof */
            proof: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Restore Revision */
            restore_revision?: number | null;
        };
        /** DashboardPresetResult */
        DashboardPresetResult: {
            /** Draft Revision */
            draft_revision: number;
            /** Expires At */
            expires_at: string | null;
            preview: components["schemas"]["DashboardPreset"] | null;
            /** Revision */
            revision: number;
        };
        /** DashboardPresetRevision */
        DashboardPresetRevision: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            preset: components["schemas"]["DashboardPreset"];
            /** Revision */
            revision: number;
        };
        /** DashboardPresetView */
        DashboardPresetView: {
            /** Analytics Enabled */
            analytics_enabled: boolean;
            /** Can Edit */
            can_edit: boolean;
            /**
             * Catalog Version
             * @constant
             */
            catalog_version: 1;
            draft: components["schemas"]["DashboardPreset"] | null;
            /** Draft Revision */
            draft_revision: number;
            effective: components["schemas"]["DashboardPreset"] | null;
            /** Fallback */
            fallback: boolean;
            /** History */
            history: components["schemas"]["DashboardPresetRevision"][];
            /** Proof */
            proof: string;
            /** Revision */
            revision: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** DashboardTool */
        DashboardTool: {
            /** Available */
            available: boolean;
            /**
             * Key
             * @enum {string}
             */
            key: "admin_dashboard" | "statistics_dashboard" | "account_dashboard" | "transaction_dashboard" | "members" | "dashboard_presets";
            /**
             * Profile
             * @enum {string}
             */
            profile: "tenant_admin" | "statistics_analyst" | "account_reviewer" | "transaction_analyst";
        };
        /** DashboardWidget */
        DashboardWidget: {
            /**
             * Key
             * @enum {string}
             */
            key: "financial_metrics" | "safe_to_spend" | "insights";
            /** Visible */
            visible: boolean;
        };
        /** DateWindowView */
        DateWindowView: {
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** DecisionHistoryEntry */
        DecisionHistoryEntry: {
            /** Reason */
            reason?: string | null;
            /** Recorded At */
            recorded_at?: string | null;
            /** Revision */
            revision: number;
            /** State */
            state?: string | null;
            /** Updated At */
            updated_at?: string | null;
        };
        /** DecisionHistoryResponse */
        DecisionHistoryResponse: {
            /**
             * Coverage
             * @enum {string}
             */
            coverage: "current_authorized" | "source_incompatible" | "captured_requires_refresh";
            /** Items */
            items: components["schemas"]["DecisionHistoryEntry"][];
            /** Next Revision */
            next_revision: number | null;
        };
        /** DelegationDecision */
        DelegationDecision: {
            /** Account Ids */
            account_ids: string[];
            /** Active */
            active: boolean;
            /**
             * Customer Id
             * Format: uuid
             */
            customer_id: string;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Expected Revision */
            expected_revision: number;
            /** Fields */
            fields: string[];
            /**
             * Profile
             * @enum {string}
             */
            profile: "statistics_analyst" | "account_reviewer" | "transaction_analyst";
            /**
             * Recipient Id
             * Format: uuid
             */
            recipient_id: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** DelegationState */
        DelegationState: {
            /** Account Ids */
            account_ids: string[];
            /** Active */
            active: boolean;
            /**
             * Customer Id
             * Format: uuid
             */
            customer_id: string;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Fields */
            fields: string[];
            /**
             * Profile
             * @enum {string}
             */
            profile: "statistics_analyst" | "account_reviewer" | "transaction_analyst";
            /**
             * Recipient Id
             * Format: uuid
             */
            recipient_id: string;
            /** Revision */
            revision: number;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** DemoConfig */
        DemoConfig: {
            /**
             * Consent Version
             * @constant
             */
            consent_version: "phase0-synthetic-v1";
            /**
             * Expense Minor
             * @default 200000
             */
            expense_minor: number;
            /**
             * Income Minor
             * @default 400000
             */
            income_minor: number;
            /** Months */
            months: number;
            /**
             * Persona
             * @enum {string}
             */
            persona: "salaried" | "family" | "freelancer" | "small_business" | "financial_stress" | "multiple_businesses";
            /**
             * Reference Date
             * Format: date
             */
            reference_date: string;
            /** Seed */
            seed: number;
            /**
             * Version
             * @default synthetic-v1
             * @constant
             */
            version: "synthetic-v1";
        };
        /** DemoCurrent */
        DemoCurrent: {
            /** Dataset Id */
            dataset_id: string | null;
        };
        /** DemoProfile */
        DemoProfile: {
            /**
             * Key
             * @enum {string}
             */
            key: "salaried" | "family" | "freelancer" | "small_business" | "financial_stress" | "multiple_businesses";
            /** Label */
            label: string;
        };
        /** DemoReceipt */
        DemoReceipt: {
            /** Account Count */
            account_count: number;
            /** Config */
            config: {
                [key: string]: string | number;
            };
            /**
             * Dataset Id
             * Format: uuid
             */
            dataset_id: string;
            /** Transaction Count */
            transaction_count: number;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** DemoReset */
        DemoReset: {
            /**
             * Dataset Id
             * Format: uuid
             */
            dataset_id: string;
        };
        /** DesignationView */
        DesignationView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /**
             * Designation
             * @enum {string}
             */
            designation: "personal" | "household" | "business" | "mixed" | "unknown";
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Revision */
            revision: number;
            /**
             * Source Workspace Id
             * Format: uuid
             */
            source_workspace_id: string;
            /** Target Workspace Id */
            target_workspace_id: string | null;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** DesignationWrite */
        DesignationWrite: {
            /**
             * Designation
             * @enum {string}
             */
            designation: "personal" | "household" | "business" | "mixed" | "unknown";
            /** Expected Revision */
            expected_revision: number;
            /** Target Workspace Id */
            target_workspace_id?: string | null;
        };
        /** DirectionalActivityView */
        DirectionalActivityView: {
            /** Allocation Count */
            allocation_count: number;
            inflows: components["schemas"]["MoneyValue"];
            outflows: components["schemas"]["MoneyValue"];
            /** Reasons */
            reasons: string[];
            signed: components["schemas"]["MoneyValue"];
            /** Transaction Count */
            transaction_count: number;
            /** Transaction Ids */
            transaction_ids: string[];
        };
        /** DisconnectReceipt */
        DisconnectReceipt: {
            /**
             * Connection Id
             * Format: uuid
             */
            connection_id: string;
            /**
             * Local Disconnected
             * @default true
             * @constant
             */
            local_disconnected: true;
            /**
             * Upstream Authorization
             * @default unconfirmed
             * @constant
             */
            upstream_authorization: "unconfirmed";
        };
        /** DiscoverAccounts */
        DiscoverAccounts: {
            /**
             * Issuer
             * @enum {string}
             */
            issuer: "mock" | "quiltt";
            /** Nonce */
            nonce: string;
        };
        /** DiscoveredAccount */
        DiscoveredAccount: {
            /** Account Id */
            account_id: string | null;
            /**
             * Stage Id
             * Format: uuid
             */
            stage_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "imported" | "needs_review";
        };
        /** DiscoveryResult */
        DiscoveryResult: {
            /** Items */
            items: components["schemas"]["DiscoveredAccount"][];
        };
        /** DocumentAcceptance */
        DocumentAcceptance: {
            /** Digest */
            digest: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "terms" | "privacy";
            /** Version */
            version: number;
        };
        /** DueInput */
        DueInput: {
            /**
             * End
             * Format: date
             */
            end: string;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** EditNote */
        EditNote: {
            /** Body */
            body?: string | null;
            /** Status */
            status?: ("new" | "under_review" | "accepted_for_planning" | "rejected" | "resolved" | "archived") | null;
            /** Title */
            title?: string | null;
            /** Version */
            version: number;
        };
        /** EnrollmentDocument */
        EnrollmentDocument: {
            /** Content */
            content: string;
            /** Digest */
            digest: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "terms" | "privacy";
            /**
             * Version
             * @default 2
             * @constant
             */
            version: 2;
        };
        /** EnrollmentDocuments */
        EnrollmentDocuments: {
            privacy: components["schemas"]["EnrollmentDocument"];
            terms: components["schemas"]["EnrollmentDocument"];
        };
        /** EnrollmentView */
        EnrollmentView: {
            /** Expires At */
            expires_at: string | null;
            /** Policy Revision */
            policy_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Revision */
            revision: number;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "approved" | "rejected" | "joining" | "completed" | "revoked" | "expired";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Workspace Id */
            workspace_id: string | null;
        };
        /** ErrorEnvelope */
        ErrorEnvelope: {
            error: components["schemas"]["ErrorInfo"];
        };
        /** ErrorInfo */
        ErrorInfo: {
            /**
             * Code
             * @enum {string}
             */
            code: "bad_request" | "unauthorized" | "forbidden" | "not_found" | "method_not_allowed" | "validation_error" | "rate_limited" | "feature_unavailable" | "not_ready" | "internal_error" | "conflict" | "request_timeout" | "payload_too_large" | "unsupported_media_type";
            /** Message */
            message: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** EvidenceRef */
        EvidenceRef: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "owner" | "recipient";
            /**
             * Object Id
             * Format: uuid
             */
            object_id: string;
            /** Revision */
            revision: string;
            /** Scope Key */
            scope_key: string;
        };
        /** ExactMedianView */
        ExactMedianView: {
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /**
             * Denominator
             * @enum {string}
             */
            denominator: "1" | "2";
            /** Numerator Minor */
            numerator_minor: string;
        };
        /** ExactRationalView */
        ExactRationalView: {
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** Denominator */
            denominator: string;
            /** Numerator */
            numerator: string;
            /**
             * Unit
             * @enum {string}
             */
            unit: "minor" | "minor_squared";
        };
        /** ExactRatioView */
        ExactRatioView: {
            /** Denominator */
            denominator: string;
            /** Numerator */
            numerator: string;
        };
        /** ExplicitRequest */
        ExplicitRequest: {
            /** Confirmed */
            confirmed: boolean;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** FinancialRecord */
        FinancialRecord: {
            category: components["schemas"]["CategoryView"];
            /** Category Revision */
            category_revision: number | null;
            /**
             * Enrichment Access
             * @enum {string}
             */
            enrichment_access: "available" | "unavailable";
            /**
             * Enrichment Status
             * @default unknown
             * @enum {string}
             */
            enrichment_status: "pending" | "partial" | "complete" | "not_applicable" | "unsupported" | "failed" | "unknown";
            purpose: components["schemas"]["PurposeView"];
            transaction: components["schemas"]["TransactionDetail"];
        };
        /** FirstAdminAccept */
        FirstAdminAccept: {
            /**
             * Confirmed
             * @constant
             */
            confirmed: true;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** FirstAdminInbox */
        FirstAdminInbox: {
            /** Items */
            items: components["schemas"]["FirstAdminInvitation"][];
        };
        /** FirstAdminInvitation */
        FirstAdminInvitation: {
            /** Display Name */
            display_name: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** FirstAdminIssue */
        FirstAdminIssue: {
            /** Expected Revision */
            expected_revision: number;
            /** Recipient Subject */
            recipient_subject: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** FirstAdminRevoke */
        FirstAdminRevoke: {
            /** Expected Revision */
            expected_revision: number;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** FlowRequest */
        FlowRequest: {
            /**
             * Period
             * @default month
             * @enum {string}
             */
            period: "day" | "week" | "month";
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** HealthResponse */
        HealthResponse: {
            /**
             * Status
             * @default healthy
             * @constant
             */
            status: "healthy";
        };
        /** HistoryPage */
        HistoryPage: {
            /**
             * Coverage
             * @default bounded_local_window
             * @constant
             */
            coverage: "bounded_local_window";
            /** Items */
            items: components["schemas"]["FinancialRecord"][];
            /** Next Cursor */
            next_cursor: string | null;
            /**
             * Provider Calls
             * @default 0
             * @constant
             */
            provider_calls: 0;
            /** Scanned */
            scanned: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** HistoryRequest */
        HistoryRequest: {
            /**
             * After Revision
             * @default 0
             */
            after_revision: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Limit
             * @default 25
             */
            limit: number;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** Incident */
        Incident: {
            /** Assignee Id */
            assignee_id: string | null;
            /**
             * Code
             * @enum {string}
             */
            code: "tenant_availability" | "restore_review";
            /** Due At */
            due_at: string | null;
            /** History */
            history: components["schemas"]["IncidentEvent"][];
            /** Proof */
            proof: string;
            /** Reassign */
            reassign: boolean;
            /** Revision */
            revision: number;
            /**
             * Severity
             * @enum {string}
             */
            severity: "warning" | "critical";
            /**
             * Source
             * @enum {string}
             */
            source: "healthy" | "failing" | "unknown";
            /**
             * State
             * @enum {string}
             */
            state: "open" | "acknowledged" | "in_progress" | "resolved";
        };
        /** IncidentChange */
        IncidentChange: {
            /** Action */
            action: ("assign" | "unassign" | "start" | "acknowledge" | "note" | "resolve" | "reopen") | ("remind" | "cancel");
            /** Assignee Id */
            assignee_id?: string | null;
            /**
             * Code
             * @enum {string}
             */
            code: "tenant_availability" | "restore_review";
            /** Due At */
            due_at?: string | null;
            /** Expected Revision */
            expected_revision: number;
            /** Note */
            note?: ("investigating" | "waiting" | "reviewed") | null;
            /** Proof */
            proof: string;
            /** Tenant Id */
            tenant_id: string | null;
        };
        /** IncidentEvent */
        IncidentEvent: {
            /**
             * Action
             * @enum {string}
             */
            action: "assign" | "unassign" | "start" | "acknowledge" | "note" | "resolve" | "reopen";
            /**
             * Actor Id
             * Format: uuid
             */
            actor_id: string;
            /** Assignee Id */
            assignee_id: string | null;
            /**
             * At
             * Format: date-time
             */
            at: string;
            /** Note */
            note: ("investigating" | "waiting" | "reviewed") | null;
            /** Revision */
            revision: number;
        };
        /** IncidentQueue */
        IncidentQueue: {
            /** Can Write */
            can_write: boolean;
            /** Items */
            items: components["schemas"]["Incident"][];
            /** Responders */
            responders: components["schemas"]["IncidentResponder"][];
            /**
             * Server Now
             * Format: date-time
             */
            server_now: string;
        };
        /** IncidentResponder */
        IncidentResponder: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Me */
            me: boolean;
        };
        /** IncomeGroupView */
        IncomeGroupView: {
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            economic_surplus: components["schemas"]["MetricValueView"];
            income: components["schemas"]["MetricValueView"];
            /** Missing Requirements */
            missing_requirements: string[];
            pending: components["schemas"]["DirectionalActivityView"] | null;
            /** Sources */
            sources: components["schemas"]["IncomeSourceView"][];
            spending: components["schemas"]["SpendingGroupView"] | null;
            unresolved: components["schemas"]["DirectionalActivityView"] | null;
            /** Warnings */
            warnings: string[];
        };
        /** IncomeReportView */
        IncomeReportView: {
            /** Groups */
            groups: components["schemas"]["IncomeGroupView"][];
            request: components["schemas"]["SpendingRequestView"];
            /** Rule Version */
            rule_version: string;
        };
        /** IncomeSourceView */
        IncomeSourceView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Allocation Count */
            allocation_count: number;
            amount: components["schemas"]["MoneyValue"];
            /** Amount Varies */
            amount_varies: boolean;
            /** Category Code */
            category_code: string;
            /** Interval Days */
            interval_days: number[];
            /** Interval Varies */
            interval_varies: boolean;
            /** Key */
            key: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "salary" | "contractor" | "business" | "other_confirmed" | "unknown_classification";
            maximum: components["schemas"]["MoneyValue"];
            mean: components["schemas"]["ExactRationalView"];
            /** Merchant */
            merchant: string | null;
            minimum: components["schemas"]["MoneyValue"];
            /** Observed Dates */
            observed_dates: string[];
            /** Transaction Count */
            transaction_count: number;
            /** Transaction Ids */
            transaction_ids: string[];
            variance: components["schemas"]["ExactRationalView"];
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** IncompatibleSeriesView */
        IncompatibleSeriesView: {
            /**
             * Evidence Status
             * @constant
             */
            evidence_status: "incompatible";
            /**
             * Requires Refresh
             * @constant
             */
            requires_refresh: true;
        };
        /** InsightContentView */
        InsightContentView: {
            /** Body Key */
            body_key: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Evidence Refs */
            evidence_refs: string[];
            /** Facts */
            facts: {
                [key: string]: string;
            };
            /** Facts Revision */
            facts_revision: string;
            /** Key */
            key: string;
            /** Policy Revision */
            policy_revision: string | null;
            /**
             * Priority
             * @enum {string}
             */
            priority: "data_integrity" | "cash_shortfall" | "informational";
            /** Profile Revision */
            profile_revision: string | null;
            /** Rule Id */
            rule_id: string;
            /** Rule Version */
            rule_version: string;
            /** Title Key */
            title_key: string;
        };
        /** InsightDismiss */
        InsightDismiss: {
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** InsightDismissWrite */
        InsightDismissWrite: {
            /** Confirmed */
            confirmed: boolean;
            decision: components["schemas"]["InsightDismiss"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** InsightFeedback */
        InsightFeedback: {
            /**
             * Action
             * @enum {string}
             */
            action: "helpful" | "not_helpful" | "reviewed";
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** InsightFeedbackWrite */
        InsightFeedbackWrite: {
            /** Confirmed */
            confirmed: boolean;
            decision: components["schemas"]["InsightFeedback"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** InsightPageResponse */
        InsightPageResponse: {
            /** Items */
            items: components["schemas"]["InsightResponse"][];
            /** Next Cursor */
            next_cursor: string | null;
        };
        /** InsightRefresh */
        InsightRefresh: {
            /**
             * Comparison Mode
             * @default custom
             * @enum {string}
             */
            comparison_mode: "equal_elapsed" | "full_months" | "custom";
            /** Confirmed */
            confirmed: boolean;
            /** Plan Id */
            plan_id?: string | null;
            /** Previous End Exclusive */
            previous_end_exclusive?: string | null;
            /** Previous Start */
            previous_start?: string | null;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** InsightResponse */
        InsightResponse: {
            /** Account Ids */
            account_ids: string[];
            content: components["schemas"]["InsightContentView"] | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Current Evidence Revision */
            current_evidence_revision: string;
            /**
             * Effective State
             * @enum {string}
             */
            effective_state: "active" | "dismissed" | "resolved" | "invalidated";
            /** Evidence Revision */
            evidence_revision: string;
            /** Facts Revision */
            facts_revision: string;
            /** Feedback */
            feedback: ("helpful" | "not_helpful") | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Key */
            key: string;
            /**
             * Period End Exclusive
             * Format: date
             */
            period_end_exclusive: string;
            /**
             * Period Start
             * Format: date
             */
            period_start: string;
            /** Reviewed */
            reviewed: boolean;
            /** Revision */
            revision: number;
            /** Rule Id */
            rule_id: string;
            /** Scope Key */
            scope_key: string;
            /**
             * State
             * @enum {string}
             */
            state: "active" | "dismissed" | "resolved";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** InsightsRefreshResponse */
        InsightsRefreshResponse: {
            /** Authority Revision */
            authority_revision: string;
            /** Dashboard Limit */
            dashboard_limit: number;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Items */
            items: components["schemas"]["InsightResponse"][];
            /** Policy Revision */
            policy_revision: string | null;
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
            /** Truncated */
            truncated: boolean;
            /** Warnings */
            warnings: string[];
        };
        /** InvitationIssue */
        InvitationIssue: {
            /**
             * Recipient
             * Format: password
             */
            recipient: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** InvitationRevoke */
        InvitationRevoke: {
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** InvitationView */
        InvitationView: {
            /**
             * Delivery State
             * @enum {string}
             */
            delivery_state: "pending" | "sending" | "captured" | "rejected" | "rate_limited" | "unknown" | "unavailable";
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /** Revision */
            revision: number;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "consumed" | "revoked" | "expired";
        };
        /** IssueOrganizationInvitation */
        IssueOrganizationInvitation: {
            /**
             * Action
             * @constant
             */
            action: "issue";
            /** Recipient Subject */
            recipient_subject: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** JoinRequest */
        JoinRequest: {
            /** Confirmed */
            confirmed: boolean;
            /**
             * Expected Revision
             * @default 0
             */
            expected_revision: number;
            /** Invitation Token */
            invitation_token?: string | null;
            privacy: components["schemas"]["DocumentAcceptance"];
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            terms: components["schemas"]["DocumentAcceptance"];
        };
        /** LifecycleAction */
        LifecycleAction: {
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** LifecycleView */
        LifecycleView: {
            /** Acquisition Enabled */
            acquisition_enabled: boolean;
            /**
             * Authorization
             * @enum {string}
             */
            authorization: "unknown" | "authorized" | "expired" | "revoked";
            /**
             * Connectivity
             * @enum {string}
             */
            connectivity: "unknown" | "initializing" | "syncing" | "active" | "needs_repair" | "degraded" | "disconnecting" | "disconnected";
            /**
             * Control
             * @enum {string}
             */
            control: "enabled" | "disconnected";
            /**
             * Coverage
             * @enum {string}
             */
            coverage: "unknown" | "initial" | "partial" | "complete";
            /**
             * Enrichment
             * @enum {string}
             */
            enrichment: "unknown" | "pending" | "partial" | "complete" | "failed";
            /**
             * Environment
             * @enum {string}
             */
            environment: "synthetic" | "sandbox";
            /** Generation */
            generation: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Next Action At */
            next_action_at: string | null;
            /**
             * Provider
             * @enum {string}
             */
            provider: "mock" | "quiltt" | "manual";
            /** Provider Observed At */
            provider_observed_at: string | null;
            /**
             * Refresh
             * @default unsupported
             * @constant
             */
            refresh: "unsupported";
            /** Repair Available */
            repair_available: boolean;
            /** Revision */
            revision: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** LiquidityReportView */
        LiquidityReportView: {
            conditional: components["schemas"]["CashPathView"] | null;
            /** Conditional Missing */
            conditional_missing: string[];
            /** Excluded Accounts */
            excluded_accounts: string[];
            /** Included Commitments */
            included_commitments: string[];
            inputs: components["schemas"]["PlanInput"];
            /**
             * Metric Id
             * @enum {string}
             */
            metric_id: "safe_to_spend_estimate" | "business_unallocated_cash";
            /** Missing Requirements */
            missing_requirements: string[];
            /** Observation Ids */
            observation_ids: string[];
            /** Pending Policy */
            pending_policy: string;
            primary: components["schemas"]["CashPathView"] | null;
            /**
             * Readiness
             * @enum {string}
             */
            readiness: "ready" | "not_ready";
            reserve: components["schemas"]["MoneyValue"] | null;
            /** Rule Version */
            rule_version: string;
            starting_cash: components["schemas"]["MoneyValue"] | null;
        };
        /** LiquidityRequest */
        LiquidityRequest: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Include Confirmed Income
             * @default false
             */
            include_confirmed_income: boolean;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** LiquidityResponse */
        LiquidityResponse: {
            /** Authority Revision */
            authority_revision: string;
            /** Balance Observed At */
            balance_observed_at: [
                string,
                string | null
            ][];
            /** Balance Revision */
            balance_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            metric_readiness: components["schemas"]["MetricReadinessView"];
            /**
             * Plan Id
             * Format: uuid
             */
            plan_id: string;
            /** Planning Revision */
            planning_revision: string;
            report: components["schemas"]["LiquidityReportView"];
            /** Revision */
            revision: string;
            /** Scope Key */
            scope_key: string;
            /** Warnings */
            warnings: string[];
        };
        /** LogoutResponse */
        LogoutResponse: {
            /** Logout Url */
            logout_url: string;
        };
        /**
         * ManagementProof
         * @description Current metadata, not a bearer credential or financial TenantScope.
         */
        ManagementProof: {
            /**
             * Capability
             * @enum {string}
             */
            capability: "registry_read" | "tenant_lifecycle" | "first_admin_bootstrap" | "configuration_publish";
            /**
             * Grant Id
             * Format: uuid
             */
            grant_id: string;
            /** Revision */
            revision: number;
            /**
             * Scope Kind
             * @enum {string}
             */
            scope_kind: "platform" | "tenant";
            /** Tenant Id */
            tenant_id?: string | null;
        };
        /** ManualAccountCreate */
        ManualAccountCreate: {
            /**
             * Account Type
             * @default checking
             * @enum {string}
             */
            account_type: "checking" | "savings" | "credit_card" | "loan" | "other";
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /** Name */
            name: string;
            /**
             * Ownership
             * @default unknown
             * @enum {string}
             */
            ownership: "individual" | "joint" | "business" | "unknown";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Usage
             * @default unknown
             * @enum {string}
             */
            usage: "personal" | "business" | "mixed" | "unknown";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** MetricComparisonView */
        MetricComparisonView: {
            absolute_change: components["schemas"]["MoneyValue"] | null;
            /** Basis */
            basis: string;
            /** Comparable */
            comparable: boolean;
            /** Current Ids */
            current_ids: string[];
            current_observed: components["schemas"]["MoneyValue"] | null;
            /** Metric Id */
            metric_id: string;
            observed_change: components["schemas"]["MoneyValue"] | null;
            /** Observed Count Change */
            observed_count_change: number | null;
            /** Previous Ids */
            previous_ids: string[];
            previous_observed: components["schemas"]["MoneyValue"] | null;
            relative_change: components["schemas"]["ExactRatioView"] | null;
            /** Warnings */
            warnings: string[];
        };
        /** MetricReadinessView */
        MetricReadinessView: {
            /** Basis */
            basis: string;
            /** Comparison Eligible */
            comparison_eligible: boolean;
            /** Currency */
            currency: ("USD" | "EUR") | null;
            /** Definition Version */
            definition_version: string;
            /** Exponent */
            exponent: 2 | null;
            /** Metric Id */
            metric_id: string;
            /** Missing Requirements */
            missing_requirements: string[];
            /** Observed Subset Available */
            observed_subset_available: boolean;
            /** Profile Id */
            profile_id: string | null;
            /** Profile Revision */
            profile_revision: string | null;
            /** Profile Version */
            profile_version: string | null;
            /** Rule Version */
            rule_version: string;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "ready_with_warnings" | "not_ready" | "unknown";
            /** Value */
            value: null;
            /** Warnings */
            warnings: string[];
        };
        /** MetricValueView */
        MetricValueView: {
            /** Basis */
            basis: string;
            /** Comparison Eligible */
            comparison_eligible: boolean;
            complete: components["schemas"]["MoneyValue"] | null;
            /** Metric Id */
            metric_id: string;
            /** Missing Requirements */
            missing_requirements: string[];
            observed: components["schemas"]["MoneyValue"] | null;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "ready_with_warnings" | "not_ready" | "unknown";
            /** Transaction Ids */
            transaction_ids: string[];
            /** Warnings */
            warnings: string[];
        };
        /** MockRepairView */
        MockRepairView: {
            /**
             * Connection Id
             * Format: uuid
             */
            connection_id: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * State
             * @enum {string}
             */
            state: "open" | "verified" | "cancelled";
        };
        /** MoneyInput */
        MoneyInput: {
            /** Amount Minor */
            amount_minor: string;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @default 2
             * @constant
             */
            currency_exponent: 2;
        };
        /** MoneyValue */
        MoneyValue: {
            /** Amount Minor */
            amount_minor: string;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
        };
        /** NewNote */
        NewNote: {
            /** Body */
            body: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "general_note" | "customer_feedback" | "feature_request" | "question" | "bug_report" | "design_suggestion" | "implementation_note" | "decision_proposal";
            /** Parent Id */
            parent_id?: string | null;
            /** Target */
            target: string;
            /** Title */
            title: string;
            /**
             * Visibility
             * @default customer
             * @enum {string}
             */
            visibility: "customer" | "internal";
        };
        /** NextExpectedView */
        NextExpectedView: {
            /**
             * End Inclusive
             * Format: date
             */
            end_inclusive: string;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** ObjectRequest */
        ObjectRequest: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** OccurrenceInput */
        OccurrenceInput: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            amount: components["schemas"]["AmountInput"] | null;
            due: components["schemas"]["DueInput"] | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "bill" | "essential_spending" | "debt_payment" | "expected_income";
            /**
             * Origin
             * @default manual
             * @enum {string}
             */
            origin: "manual" | "recurring";
            /** Series Id */
            series_id?: string | null;
            /**
             * State
             * @default confirmed
             * @enum {string}
             */
            state: "confirmed" | "dismissed";
        };
        /** OccurrenceWrite */
        OccurrenceWrite: {
            /** Confirmed */
            confirmed: boolean;
            data: components["schemas"]["OccurrenceInput"];
            decision: components["schemas"]["WriteDecision"];
            /**
             * Plan Id
             * Format: uuid
             */
            plan_id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** OrganizationActivity */
        OrganizationActivity: {
            /** Items */
            items: components["schemas"]["OrganizationEvent"][];
            /** Next Offset */
            next_offset: number | null;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** OrganizationEvent */
        OrganizationEvent: {
            /**
             * Action
             * @enum {string}
             */
            action: "membership.update" | "settings.update" | "invitation.issue" | "invitation.resend" | "invitation.cancel" | "invitation.accept";
            /**
             * Actor Id
             * Format: uuid
             */
            actor_id: string;
            /** Fields */
            fields: ("display_name" | "logo_asset" | "role" | "active")[];
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Revision */
            revision: number;
        };
        /** OrganizationInvitation */
        OrganizationInvitation: {
            /** Can Resend */
            can_resend: boolean;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Invitation Id
             * Format: uuid
             */
            invitation_id: string;
            /** Revision */
            revision: number;
            /**
             * Status
             * @enum {string}
             */
            status: "pending" | "expired" | "cancelled" | "accepted" | "invalidated";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** OrganizationInvitationInbox */
        OrganizationInvitationInbox: {
            /** Items */
            items: components["schemas"]["CapturedOrganizationInvitation"][];
        };
        /** OrganizationInvitations */
        OrganizationInvitations: {
            /** Items */
            items: components["schemas"]["OrganizationInvitation"][];
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** OrganizationSettings */
        OrganizationSettings: {
            /** Display Name */
            display_name: string;
            /** Logo Asset */
            logo_asset: "orbit" | null;
            /** Proof */
            proof: string;
            /** Settings Version */
            settings_version: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** OrganizationSettingsChange */
        OrganizationSettingsChange: {
            /** Display Name */
            display_name: string;
            /** Expected Version */
            expected_version: number;
            /** Logo Asset */
            logo_asset: "orbit" | null;
            /** Proof */
            proof: string;
        };
        /** OwnerEvidencePage */
        OwnerEvidencePage: {
            /** Cache Key */
            cache_key: string;
            /**
             * Coverage
             * @constant
             */
            coverage: "bounded_local_window";
            /** Cursor */
            cursor: string | null;
            /** Evidence */
            evidence: components["schemas"]["EvidenceRef"][];
            /** Items */
            items: components["schemas"]["FinancialRecord"][];
            /** Limit */
            limit: number;
            /** Next Cursor */
            next_cursor: string | null;
            /** Revision */
            revision: string;
            /** Scope Key */
            scope_key: string;
        };
        /** OwnerEvidenceRequest */
        OwnerEvidenceRequest: {
            query: components["schemas"]["AnalyticsQuery"];
            reference: components["schemas"]["EvidenceRef"];
        };
        /** OwnerMetricEvidenceRequest */
        OwnerMetricEvidenceRequest: {
            query: components["schemas"]["AnalyticsQuery"];
            /** Source Revision */
            source_revision: string;
            /** Transaction Ids */
            transaction_ids: string[];
        };
        /**
         * OwnerMetricEvidenceResponse
         * @description Current source facts for IDs from one exact metric contribution window.
         *
         *     Bank amounts are not bucket amounts: allocations, linked refunds and
         *     economic exclusions remain the authoritative producer's separate result.
         */
        OwnerMetricEvidenceResponse: {
            /** Authority Revision */
            authority_revision: string;
            /**
             * Coverage
             * @default bounded_local_window
             * @constant
             */
            coverage: "bounded_local_window";
            /** Evidence */
            evidence: components["schemas"]["EvidenceRef"][];
            /** Items */
            items: components["schemas"]["FinancialRecord"][];
            /** Scope Key */
            scope_key: string;
            /** Source Revision */
            source_revision: string;
            /** Truncated */
            truncated: boolean;
        };
        /** OwnerPageRequest */
        OwnerPageRequest: {
            /** Cursor */
            cursor?: string | null;
            /**
             * Limit
             * @default 25
             */
            limit: number;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** OwnerRequest */
        OwnerRequest: {
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** PageRequest */
        PageRequest: {
            /** Cursor */
            cursor?: string | null;
            /**
             * Limit
             * @default 25
             */
            limit: number;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** PeriodPairView */
        PeriodPairView: {
            current: components["schemas"]["DateWindowView"];
            /**
             * Mode
             * @enum {string}
             */
            mode: "equal_elapsed" | "full_months" | "custom";
            previous: components["schemas"]["DateWindowView"];
            /** Requested As Of */
            requested_as_of: string | null;
            /** Warnings */
            warnings: string[];
        };
        /** PlanDecision */
        PlanDecision: {
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** PlanInput */
        PlanInput: {
            /** Account Ids */
            account_ids: string[];
            coverage: components["schemas"]["CoverageInput"];
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @default 2
             * @constant
             */
            currency_exponent: 2;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Reserves */
            reserves?: components["schemas"]["ReserveInput"][] | null;
            /**
             * Start
             * Format: date
             */
            start: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** PlanningCalendarResponse */
        PlanningCalendarResponse: {
            /** Evidence Revision */
            evidence_revision: string;
            inputs: components["schemas"]["PlanInput"];
            /** Items */
            items: components["schemas"]["PlanningOccurrenceView"][];
            /** Plan Revision */
            plan_revision: number;
            prepared: components["schemas"]["PreparedPlanView"];
            /** Truncated */
            truncated: boolean;
        };
        /** PlanningOccurrenceView */
        PlanningOccurrenceView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            amount: components["schemas"]["AmountInput"] | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Current Evidence Revision */
            current_evidence_revision: string;
            due: components["schemas"]["DueInput"] | null;
            /**
             * Effective State
             * @enum {string}
             */
            effective_state: "confirmed" | "dismissed" | "needs_review" | "matched_pending" | "settled";
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "bill" | "essential_spending" | "debt_payment" | "expected_income";
            /**
             * Origin
             * @default manual
             * @enum {string}
             */
            origin: "manual" | "recurring";
            /**
             * Plan Id
             * Format: uuid
             */
            plan_id: string;
            /** Reason */
            reason: string | null;
            /** Revision */
            revision: number;
            /** Series Id */
            series_id?: string | null;
            /** Series Revision */
            series_revision: number | null;
            settlement: components["schemas"]["SettlementView"] | null;
            /** Settlement Id */
            settlement_id: string | null;
            /**
             * State
             * @default confirmed
             * @enum {string}
             */
            state: "confirmed" | "dismissed";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** PlanPrepare */
        PlanPrepare: {
            data: components["schemas"]["PlanInput"];
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** PlanProof */
        PlanProof: {
            /** Evidence Revision */
            evidence_revision: string;
        };
        /** PlanView */
        PlanView: {
            /** Account Ids */
            account_ids: string[];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Currency */
            currency: string;
            /** Current Evidence Revision */
            current_evidence_revision: string;
            /**
             * Effective State
             * @enum {string}
             */
            effective_state: "confirmed" | "needs_review";
            /**
             * Id
             * Format: uuid
             */
            id: string;
            inputs: components["schemas"]["PlanInput"];
            /**
             * Owner Id
             * Format: uuid
             */
            owner_id: string;
            /** Revision */
            revision: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** PlanWrite */
        PlanWrite: {
            /** Confirmed */
            confirmed: boolean;
            data: components["schemas"]["PlanInput"];
            decision: components["schemas"]["PlanDecision"];
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** PlatformLifecycleChange */
        PlatformLifecycleChange: {
            /**
             * Action
             * @enum {string}
             */
            action: "suspend" | "archive" | "reactivate";
            /**
             * Confirmed
             * @constant
             */
            confirmed: true;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Reason
             * @enum {string}
             */
            reason: "security" | "maintenance" | "customer_request" | "recovery";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** PlatformPreferences */
        PlatformPreferences: {
            /** Incompatible Views */
            incompatible_views: number;
            /** Pinned Tenant Ids */
            pinned_tenant_ids: string[];
            /** Revision */
            revision: number;
            /** Saved Views */
            saved_views: components["schemas"]["PlatformSavedView"][];
        };
        /** PlatformSavedView */
        PlatformSavedView: {
            /** Name */
            name: string;
            /** Q */
            q: string;
            /**
             * Schema Version
             * @constant
             */
            schema_version: 1;
            /**
             * Sort
             * @enum {string}
             */
            sort: "name" | "newest";
            /**
             * Status
             * @enum {string}
             */
            status: "all" | "draft" | "active" | "suspended" | "archived";
        };
        /** PlatformTenant */
        PlatformTenant: {
            /** Bootstrap Expires At */
            bootstrap_expires_at: string | null;
            /** Bootstrap Id */
            bootstrap_id: string | null;
            /** Display Name */
            display_name: string;
            /** Has Admin */
            has_admin: boolean;
            /** Revision */
            revision: number;
            /** Slug */
            slug: string;
            /**
             * Status
             * @enum {string}
             */
            status: "draft" | "active" | "suspended" | "archived";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** PlatformTenantCreate */
        PlatformTenantCreate: {
            /** Display Name */
            display_name: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Slug */
            slug: string;
        };
        /** PlatformTenantPage */
        PlatformTenantPage: {
            /** Items */
            items: components["schemas"]["PlatformTenant"][];
            /** Next Offset */
            next_offset: number | null;
        };
        /** PreparedOccurrence */
        PreparedOccurrence: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            amount: components["schemas"]["AmountInput"] | null;
            due: components["schemas"]["DueInput"] | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "bill" | "essential_spending" | "debt_payment" | "expected_income";
            /**
             * Origin
             * @enum {string}
             */
            origin: "manual" | "recurring";
            /** Series Id */
            series_id: string | null;
            /**
             * State
             * @enum {string}
             */
            state: "confirmed" | "dismissed" | "needs_review" | "matched_pending" | "settled";
        };
        /** PreparedPlanView */
        PreparedPlanView: {
            /** Calendar */
            calendar: components["schemas"]["CalendarEntryView"][];
            /** Conditional Income */
            conditional_income: components["schemas"]["PreparedOccurrence"][];
            /** Conditional Missing */
            conditional_missing: string[];
            /** Estimate */
            estimate: null;
            incremental_reserve: components["schemas"]["MoneyValue"] | null;
            /** Missing Requirements */
            missing_requirements: string[];
            /** Outflows */
            outflows: components["schemas"]["PreparedOccurrence"][];
            /**
             * Readiness
             * @enum {string}
             */
            readiness: "ready" | "not_ready";
            reserve_floor: components["schemas"]["MoneyValue"] | null;
        };
        /** PresentationChange */
        PresentationChange: {
            /** Choice */
            choice: ("CLASSIC" | "MODERN") | null;
            /** Expected Revision */
            expected_revision: number;
        };
        /** PresentationPreference */
        PresentationPreference: {
            /** Choice */
            choice: ("CLASSIC" | "MODERN") | null;
            /**
             * Contract Version
             * @default presentation-v1
             * @constant
             */
            contract_version: "presentation-v1";
            /**
             * Default Mode
             * @enum {string}
             */
            default_mode: "CLASSIC" | "MODERN";
            /**
             * Effective Mode
             * @enum {string}
             */
            effective_mode: "CLASSIC" | "MODERN";
            /** Fallback Reason */
            fallback_reason: "modern_unavailable" | null;
            /** Modern Available */
            modern_available: boolean;
            /**
             * Principal Id
             * Format: uuid
             */
            principal_id: string;
            /** Revision */
            revision: number;
            /** Rollout Revision */
            rollout_revision: number;
            /** Updated At */
            updated_at: string | null;
        };
        /** Principal */
        Principal: {
            /** Email */
            email: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
        };
        /** PrivacyAction */
        PrivacyAction: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "export" | "delete";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Scope */
            scope: components["schemas"]["WorkspacePrivacyScope"] | components["schemas"]["ProjectionPrivacyScope"];
        };
        /** PrivacyJob */
        PrivacyJob: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Expires At */
            expires_at: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "export" | "delete";
            /** Revision */
            revision: number;
            /** Scope */
            scope: components["schemas"]["WorkspacePrivacyScope"] | components["schemas"]["ProjectionPrivacyScope"];
            /** Stages */
            stages: components["schemas"]["StageReceipt"][];
            /**
             * Status
             * @enum {string}
             */
            status: "queued" | "running" | "waiting_external" | "waiting_backup" | "ready" | "completed" | "failed" | "expired" | "cancelled";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** PrivacyJobPage */
        PrivacyJobPage: {
            /** Items */
            items: components["schemas"]["PrivacyJob"][];
            /** Next Offset */
            next_offset: number | null;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** ProjectionPrivacyScope */
        ProjectionPrivacyScope: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "business_projection";
            /**
             * Projection Id
             * Format: uuid
             */
            projection_id: string;
        };
        /** ProjectMember */
        ProjectMember: {
            /**
             * Role
             * @enum {string}
             */
            role: "administrator" | "developer" | "owner" | "reviewer" | "viewer";
            /**
             * Status
             * @enum {string}
             */
            status: "active" | "revoked";
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
        };
        /** PublicationConfiguration */
        PublicationConfiguration: {
            /**
             * Catalog Version
             * @constant
             */
            catalog_version: 1;
            ceiling: components["schemas"]["TenantCapabilities"];
            current: components["schemas"]["ConfigurationSnapshot"] | null;
            documents: components["schemas"]["EnrollmentDocuments"];
            draft: components["schemas"]["ConfigurationSnapshot"] | null;
            /** Draft Revision */
            draft_revision: number;
            /** History */
            history: components["schemas"]["ConfigurationPublication"][];
            /** Proof */
            proof: string;
            /** Publication Revision */
            publication_revision: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Tenant Revision */
            tenant_revision: number;
        };
        /** PublicationView */
        PublicationView: {
            payload: components["schemas"]["PublicBrandPayload"];
            /** Policy Revision */
            policy_revision: number;
            /** Published */
            published: boolean;
            /** Revision */
            revision: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** PublicBrandPayload */
        PublicBrandPayload: {
            /** Accent Color */
            accent_color: string;
            /** Allowed Methods */
            allowed_methods: ("username_password" | "email_password" | "phone" | "google" | "apple" | "facebook")[];
            /** Canvas Color */
            canvas_color: string;
            /** Display Name */
            display_name: string;
            /**
             * Enrollment Mode
             * @default invite_only
             * @enum {string}
             */
            enrollment_mode: "closed" | "invite_only" | "approval_required" | "open_customer";
            /**
             * Logo Asset
             * @default orbit
             * @constant
             */
            logo_asset: "orbit";
            /**
             * Logo Revision
             * @default 1
             * @constant
             */
            logo_revision: 1;
            /**
             * Privacy Path
             * @default /privacy
             * @constant
             */
            privacy_path: "/privacy";
            /**
             * Support Path
             * @default /support
             * @constant
             */
            support_path: "/support";
            /**
             * Terms Path
             * @default /terms
             * @constant
             */
            terms_path: "/terms";
            /** Text Color */
            text_color: string;
        };
        /** PublicBrandView */
        PublicBrandView: {
            /** Accent Color */
            accent_color: string;
            /** Canvas Color */
            canvas_color: string;
            /** Display Name */
            display_name: string;
            /**
             * Enrollment Mode
             * @enum {string}
             */
            enrollment_mode: "closed" | "invite_only" | "approval_required" | "open_customer";
            /**
             * Logo Asset
             * @constant
             */
            logo_asset: "orbit";
            /**
             * Logo Revision
             * @default 1
             * @constant
             */
            logo_revision: 1;
            /** Methods */
            methods: components["schemas"]["PublishedMethod"][];
            /** Policy Revision */
            policy_revision: number;
            /**
             * Privacy Path
             * @constant
             */
            privacy_path: "/privacy";
            /** Revision */
            revision: number;
            /** Slug */
            slug: string;
            /**
             * Support Path
             * @constant
             */
            support_path: "/support";
            /**
             * Terms Path
             * @constant
             */
            terms_path: "/terms";
            /** Text Color */
            text_color: string;
        };
        /** PublishedMethod */
        PublishedMethod: {
            /**
             * Level
             * @constant
             */
            level: "L1";
            /**
             * Method
             * @enum {string}
             */
            method: "username_password" | "email_password" | "phone" | "google" | "apple" | "facebook";
            /**
             * State
             * @enum {string}
             */
            state: "verified" | "not_configured" | "compatibility_unverified";
        };
        /** PurposeConfirmation */
        PurposeConfirmation: {
            /** Entries */
            entries?: components["schemas"]["AllocationEntry"][] | null;
            /** Input Token */
            input_token: string;
            /**
             * Purpose
             * @enum {string}
             */
            purpose: "personal" | "business" | "mixed" | "transfer" | "unknown";
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Review Revision */
            review_revision: number;
            /**
             * State
             * @default confirmed
             * @enum {string}
             */
            state: "confirmed" | "rejected";
        };
        /** PurposeView */
        PurposeView: {
            /** Confirmed */
            confirmed: boolean;
            /** Input Token */
            input_token: string;
            /** Needs Review */
            needs_review: boolean;
            /** Purpose */
            purpose: string;
            /** Reasons */
            reasons: string[];
            /** Review Revision */
            review_revision: number;
            /** Review State */
            review_state: string;
        };
        /** QualityDimension */
        QualityDimension: {
            /** Name */
            name: string;
            /** Reasons */
            reasons: string[];
            /** Status */
            status: string;
        };
        /** QualityEvaluation */
        QualityEvaluation: {
            /** Accounts */
            accounts: components["schemas"]["AccountObservation"][];
            /** Accounts Truncated */
            accounts_truncated: boolean;
            /** Balance Max Age Hours */
            balance_max_age_hours: number;
            /** Capability */
            capability: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Groups */
            groups: components["schemas"]["QualityGroup"][];
            /** Purpose */
            purpose: string;
            /** Records Truncated */
            records_truncated: boolean;
            /** Rule Version */
            rule_version: string;
            /** Status */
            status: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Transaction Max Age Hours */
            transaction_max_age_hours: number;
            /** Warnings */
            warnings: string[];
        };
        /** QualityGroup */
        QualityGroup: {
            /** Capability */
            capability: string;
            /** Currency */
            currency: string;
            /** Dimensions */
            dimensions: components["schemas"]["QualityDimension"][];
            /**
             * End
             * Format: date
             */
            end: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Exponent */
            exponent: number;
            /** Metrics */
            metrics: components["schemas"]["QualityMetric"][];
            /** Missing Requirements */
            missing_requirements: string[];
            /** Policy Version */
            policy_version: string;
            /** Purpose */
            purpose: string;
            /** Rule Version */
            rule_version: string;
            /**
             * Start
             * Format: date
             */
            start: string;
            /** Status */
            status: string;
            /** Warnings */
            warnings: string[];
        };
        /** QualityMetric */
        QualityMetric: {
            /** Basis */
            basis: string;
            /** Denominator */
            denominator: number | null;
            /** Name */
            name: string;
            /** Numerator */
            numerator: number;
        };
        /** ReadinessRequest */
        ReadinessRequest: {
            /** Metric Id */
            metric_id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** ReadinessResponse */
        ReadinessResponse: {
            /** Authority Revision */
            authority_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Groups */
            groups: components["schemas"]["MetricReadinessView"][];
            /** Metric Id */
            metric_id: string;
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "ready_with_warnings" | "not_ready" | "unknown";
            /** Value */
            value: null;
        };
        /** ReadyPrivacyAction */
        ReadyPrivacyAction: {
            action: components["schemas"]["PrivacyAction"];
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** ReadyResponse */
        ReadyResponse: {
            /**
             * Status
             * @default ready
             * @constant
             */
            status: "ready";
        };
        /** RecipientEvidencePage */
        RecipientEvidencePage: {
            /** Cache Key */
            cache_key: string;
            /**
             * Coverage
             * @default selected_grants_only
             * @constant
             */
            coverage: "selected_grants_only";
            /** Evidence */
            evidence: components["schemas"]["EvidenceRef"][];
            /** Items */
            items: components["schemas"]["BusinessProjection"][];
            /** Limit */
            limit: number;
            /** Next Offset */
            next_offset: number | null;
            /** Offset */
            offset: number;
            /** Revision */
            revision: string;
            /** Scope Key */
            scope_key: string;
        };
        /** RecipientEvidencePageRequest */
        RecipientEvidencePageRequest: {
            /**
             * Limit
             * @default 25
             */
            limit: number;
            /**
             * Offset
             * @default 0
             */
            offset: number;
            selection: components["schemas"]["RecipientQuery"];
        };
        /** RecipientEvidenceResolveRequest */
        RecipientEvidenceResolveRequest: {
            reference: components["schemas"]["EvidenceRef"];
            selection: components["schemas"]["RecipientQuery"];
        };
        /** RecipientGroup */
        RecipientGroup: {
            /** Amount Minor */
            amount_minor: string;
            /**
             * Business Id
             * Format: uuid
             */
            business_id: string;
            /** Count */
            count: number;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Merchant */
            merchant: string | null;
        };
        /** RecipientQuery */
        RecipientQuery: {
            /**
             * Business Id
             * Format: uuid
             */
            business_id: string;
            /** Projection Ids */
            projection_ids: string[];
        };
        /** RecipientSummaryData */
        RecipientSummaryData: {
            /**
             * Coverage
             * @constant
             */
            coverage: "selected_grants_only";
            /** Groups */
            groups: components["schemas"]["RecipientGroup"][];
            /** Items */
            items: components["schemas"]["BusinessProjection"][];
            /**
             * Metric
             * @constant
             */
            metric: "granted_business_expenses_v1";
            /** Reason */
            reason: ("unproven_overlap" | "canonical_proof_unavailable") | null;
            /** Revision */
            revision: string;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "withheld";
            /** Totals */
            totals: components["schemas"]["RecipientTotal"][];
        };
        /** RecipientSummaryResponse */
        RecipientSummaryResponse: {
            /** Cache Key */
            cache_key: string;
            data: components["schemas"]["RecipientSummaryData"];
            /** Evidence */
            evidence: components["schemas"]["EvidenceRef"][];
            /** Scope Key */
            scope_key: string;
        };
        /** RecipientTotal */
        RecipientTotal: {
            /** Amount Minor */
            amount_minor: string;
            /**
             * Business Id
             * Format: uuid
             */
            business_id: string;
            /** Count */
            count: number;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
        };
        /** RecurringPageResponse */
        RecurringPageResponse: {
            /** Items */
            items: components["schemas"]["RecurringSeriesResponse"][];
            /** Next Cursor */
            next_cursor: string | null;
        };
        /** RecurringRefreshResponse */
        RecurringRefreshResponse: {
            /** Authority Revision */
            authority_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            /** Ignored Transaction Ids */
            ignored_transaction_ids: string[];
            /** Items */
            items: components["schemas"]["RecurringSeriesResponse"][];
            /** Method Version */
            method_version: string;
            /** Revision */
            revision: string;
            /** Scope Key */
            scope_key: string;
            /** Truncated */
            truncated: boolean;
            /** Warnings */
            warnings: string[];
        };
        /** RecurringSeriesResponse */
        RecurringSeriesResponse: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Candidate */
            candidate: components["schemas"]["SeriesCandidateView"] | components["schemas"]["IncompatibleSeriesView"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Current Evidence Revision */
            current_evidence_revision: string;
            /**
             * Effective State
             * @enum {string}
             */
            effective_state: "inferred" | "needs_review" | "possibly_inactive" | "confirmed" | "paused" | "dismissed" | "ended";
            /** Evidence Revision */
            evidence_revision: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Key */
            key: string;
            override: components["schemas"]["SeriesOverrideView"];
            /** Revision */
            revision: number;
            /**
             * State
             * @enum {string}
             */
            state: "inferred" | "needs_review" | "possibly_inactive" | "confirmed" | "paused" | "dismissed" | "ended";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** RefreshFeedback */
        RefreshFeedback: {
            /** Next Action At */
            next_action_at: string | null;
            /**
             * Reason
             * @default refresh_not_enabled
             * @constant
             */
            reason: "refresh_not_enabled";
            /**
             * Status
             * @default unsupported
             * @constant
             */
            status: "unsupported";
        };
        /** RelationshipDraft */
        RelationshipDraft: {
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @default 2
             * @constant
             */
            currency_exponent: 2;
            /** Evidence Revision */
            evidence_revision: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "internal_transfer" | "credit_card_payment" | "refund" | "reversal" | "financing" | "owner_transfer_candidate" | "reimbursement_candidate";
            /** Matched Amount Minor */
            matched_amount_minor: string;
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Target Id */
            target_id?: string | null;
        };
        /** RelationshipObjectRequest */
        RelationshipObjectRequest: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** RelationshipPageRequest */
        RelationshipPageRequest: {
            /** Cursor */
            cursor?: string | null;
            /**
             * Limit
             * @default 25
             */
            limit: number;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** RelationshipPageResponse */
        RelationshipPageResponse: {
            /** Authority Revision */
            authority_revision: string;
            /**
             * Coverage
             * @default bounded_local_window
             * @constant
             */
            coverage: "bounded_local_window";
            /** Items */
            items: components["schemas"]["RelationshipView"][];
            /** Next Cursor */
            next_cursor: string | null;
            /** Scope Key */
            scope_key: string;
        };
        /** RelationshipPrepareRequest */
        RelationshipPrepareRequest: {
            query: components["schemas"]["AnalyticsQuery"];
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Target Id */
            target_id?: string | null;
        };
        /** RelationshipProof */
        RelationshipProof: {
            /** Authority Revision */
            authority_revision: string;
            /** Evidence Revision */
            evidence_revision: string;
            /** Scope Key */
            scope_key: string;
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Target Id */
            target_id: string | null;
        };
        /** RelationshipProposeRequest */
        RelationshipProposeRequest: {
            /** Confirmed */
            confirmed: boolean;
            data: components["schemas"]["RelationshipDraft"];
            query: components["schemas"]["AnalyticsQuery"];
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** RelationshipResponse */
        RelationshipResponse: {
            /** Authority Revision */
            authority_revision: string;
            relationship: components["schemas"]["RelationshipView"];
            /** Scope Key */
            scope_key: string;
        };
        /** RelationshipReview */
        RelationshipReview: {
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /** Matched Amount Minor */
            matched_amount_minor?: string | null;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "confirmed" | "rejected";
        };
        /** RelationshipReviewRequest */
        RelationshipReviewRequest: {
            /** Confirmed */
            confirmed: boolean;
            decision: components["schemas"]["RelationshipReview"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** RelationshipView */
        RelationshipView: {
            /**
             * Auto Confirm Eligible
             * @default false
             * @constant
             */
            auto_confirm_eligible: false;
            /**
             * Auto Confirm Reason
             * @default no_verified_source_link
             * @constant
             */
            auto_confirm_reason: "no_verified_source_link";
            /** Confirmed At */
            confirmed_at: string | null;
            /** Confirmed By */
            confirmed_by: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** Current Evidence Revision */
            current_evidence_revision: string;
            /** Evidence Codes */
            evidence_codes: string[];
            /** Evidence Revision */
            evidence_revision: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "internal_transfer" | "credit_card_payment" | "refund" | "reversal" | "financing" | "owner_transfer_candidate" | "reimbursement_candidate";
            /** Matched Amount Minor */
            matched_amount_minor: string;
            /**
             * Method Version
             * @constant
             */
            method_version: "economic_relationships_v1";
            /** Revision */
            revision: number;
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Source Revision */
            source_revision: number;
            /**
             * State
             * @enum {string}
             */
            state: "candidate" | "confirmed" | "rejected" | "invalidated" | "needs_review";
            /** Target Id */
            target_id: string | null;
            /** Target Revision */
            target_revision: number | null;
            /** Target Workspace Id */
            target_workspace_id: string | null;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** RepairStart */
        RepairStart: {
            /** Confirmed */
            confirmed: boolean;
            /**
             * Consent Version
             * @enum {string}
             */
            consent_version: "lifecycle-synthetic-v1" | "sandbox-repair-v1";
            /** Expected Revision */
            expected_revision: number;
            /** Nonce */
            nonce: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** ReserveInput */
        ReserveInput: {
            amount: components["schemas"]["MoneyInput"];
            /**
             * Covers
             * @default []
             */
            covers: string[];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Mode
             * @enum {string}
             */
            mode: "minimum_floor" | "incremental" | "already_excluded";
            /**
             * Purpose
             * @default other
             * @enum {string}
             */
            purpose: "emergency" | "operating" | "tax" | "goal" | "other";
        };
        /** ReviewDecision */
        ReviewDecision: {
            /**
             * Decision
             * @enum {string}
             */
            decision: "approve" | "reject" | "revoke";
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
        /** ReviewItem */
        ReviewItem: {
            /** Expires At */
            expires_at: string | null;
            /** Policy Revision */
            policy_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Revision */
            revision: number;
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "approved" | "rejected" | "joining" | "completed" | "revoked" | "expired";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Workspace Id */
            workspace_id: string | null;
        };
        /** ReviewPage */
        ReviewPage: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["ReviewItem"][];
            /**
             * Limit
             * @default 25
             * @constant
             */
            limit: 25;
            /** Offset */
            offset: number;
        };
        /** SandboxAccount */
        SandboxAccount: {
            /** Currency */
            currency: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Kind */
            kind: string;
        };
        /** SandboxAvailability */
        SandboxAvailability: {
            /** Enabled */
            enabled: boolean;
            /**
             * Expected Connectivity Origin
             * @enum {string}
             */
            expected_connectivity_origin: "MOCK" | "PLAID" | "MX" | "FINICITY";
        };
        /** SandboxCallback */
        SandboxCallback: {
            /** Connection Id */
            connection_id: string;
            /** Connector Id */
            connector_id: string;
            /**
             * Issuer
             * @constant
             */
            issuer: "quiltt";
            /** Nonce */
            nonce: string;
            /** Profile Id */
            profile_id: string;
        };
        /** SandboxLaunch */
        SandboxLaunch: {
            /** Accounts */
            accounts: components["schemas"]["SandboxAccount"][];
            /** Connector Id */
            connector_id: string;
            /**
             * Environment
             * @default sandbox
             * @constant
             */
            environment: "sandbox";
            /**
             * Expected Connectivity Origin
             * @enum {string}
             */
            expected_connectivity_origin: "MOCK" | "PLAID" | "MX" | "FINICITY";
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Issuer
             * @default quiltt
             * @constant
             */
            issuer: "quiltt";
            /** Profile Id */
            profile_id: string;
            /** Session Token */
            session_token: string;
            /**
             * State
             * @enum {string}
             */
            state: "reserved" | "issuing" | "issued" | "verified" | "cancelled";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** SandboxRepairLaunch */
        SandboxRepairLaunch: {
            /** Accounts */
            accounts: components["schemas"]["SandboxAccount"][];
            /**
             * Connection Id
             * Format: uuid
             */
            connection_id: string;
            /** Connector Id */
            connector_id: string;
            /**
             * Environment
             * @default sandbox
             * @constant
             */
            environment: "sandbox";
            /**
             * Expected Connectivity Origin
             * @enum {string}
             */
            expected_connectivity_origin: "MOCK" | "PLAID" | "MX" | "FINICITY";
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Issuer
             * @default quiltt
             * @constant
             */
            issuer: "quiltt";
            /** Profile Id */
            profile_id: string;
            /** Session Token */
            session_token: string;
            /** Source Connection Id */
            source_connection_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "reserved" | "issuing" | "issued" | "verified" | "cancelled";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** SandboxStart */
        SandboxStart: {
            /** Confirmed */
            confirmed: boolean;
            /**
             * Consent Version
             * @constant
             */
            consent_version: "sandbox-connect-v1";
            /**
             * Expected Connectivity Origin
             * @default MOCK
             * @enum {string}
             */
            expected_connectivity_origin: "MOCK" | "PLAID" | "MX" | "FINICITY";
            /** Nonce */
            nonce: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** SandboxView */
        SandboxView: {
            /** Accounts */
            accounts: components["schemas"]["SandboxAccount"][];
            /**
             * Environment
             * @default sandbox
             * @constant
             */
            environment: "sandbox";
            /**
             * Expected Connectivity Origin
             * @enum {string}
             */
            expected_connectivity_origin: "MOCK" | "PLAID" | "MX" | "FINICITY";
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Issuer
             * @default quiltt
             * @constant
             */
            issuer: "quiltt";
            /**
             * State
             * @enum {string}
             */
            state: "reserved" | "issuing" | "issued" | "verified" | "cancelled";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** SavePlatformPreferences */
        SavePlatformPreferences: {
            /** Expected Revision */
            expected_revision: number;
            /** Pinned Tenant Ids */
            pinned_tenant_ids: string[];
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Saved Views */
            saved_views: components["schemas"]["PlatformSavedView"][];
        };
        /** ScopeResponse */
        ScopeResponse: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "workspace" | "unified";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** SeriesCandidateView */
        SeriesCandidateView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /**
             * Cadence
             * @enum {string}
             */
            cadence: "weekly" | "biweekly" | "semimonthly" | "monthly" | "quarterly" | "annual" | "ambiguous";
            /** Delivery */
            delivery?: "captured_requires_refresh" | null;
            /**
             * Direction
             * @enum {string}
             */
            direction: "inflow" | "outflow";
            /**
             * Evaluated On
             * Format: date
             */
            evaluated_on: string;
            /**
             * Evidence Level
             * @enum {string}
             */
            evidence_level: "low" | "moderate";
            /** Evidence Revision */
            evidence_revision: string;
            /** Key */
            key: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "expense" | "income" | "transfer" | "card_repayment" | "financing";
            /**
             * Last Observed Date
             * Format: date
             */
            last_observed_date: string;
            max_amount: components["schemas"]["MoneyValue"];
            /** Merchant */
            merchant: string;
            /** Method Version */
            method_version: string;
            min_amount: components["schemas"]["MoneyValue"];
            /** Missing Requirements */
            missing_requirements: string[];
            next_expected: components["schemas"]["NextExpectedView"] | null;
            period: components["schemas"]["SeriesPeriodView"];
            /** Source Revisions */
            source_revisions: number[];
            /**
             * Status
             * @enum {string}
             */
            status: "inferred" | "needs_review" | "possibly_inactive";
            /** Transaction Ids */
            transaction_ids: string[];
            typical_amount: components["schemas"]["MoneyValue"];
            /** Variable */
            variable: boolean;
            /** Warnings */
            warnings: string[];
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** SeriesOverrideView */
        SeriesOverrideView: {
            /** Amount Minor */
            amount_minor?: string | null;
            /** Cadence */
            cadence?: ("weekly" | "biweekly" | "semimonthly" | "monthly" | "quarterly" | "annual") | null;
            /** Expected End */
            expected_end?: string | null;
            /** Expected Start */
            expected_start?: string | null;
        };
        /** SeriesPeriodView */
        SeriesPeriodView: {
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** SeriesReview */
        SeriesReview: {
            /** Amount Minor */
            amount_minor?: string | null;
            /** Cadence */
            cadence?: ("weekly" | "biweekly" | "semimonthly" | "monthly" | "quarterly" | "annual") | null;
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected End */
            expected_end?: string | null;
            /** Expected Revision */
            expected_revision: number;
            /** Expected Start */
            expected_start?: string | null;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "confirmed" | "paused" | "dismissed" | "ended";
        };
        /** SeriesWrite */
        SeriesWrite: {
            /** Confirmed */
            confirmed: boolean;
            decision: components["schemas"]["SeriesReview"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** SettlementDecision */
        SettlementDecision: {
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /** Source Revision */
            source_revision?: number | null;
            /** Transaction Id */
            transaction_id: string | null;
        };
        /** SettlementView */
        SettlementView: {
            /**
             * Cash Reflection
             * @constant
             */
            cash_reflection: "unverified";
            /** Source Revision */
            source_revision: number;
            /**
             * Status
             * @enum {string}
             */
            status: "posted" | "pending";
            /**
             * Transaction Id
             * Format: uuid
             */
            transaction_id: string;
        };
        /** SettlementWrite */
        SettlementWrite: {
            /** Confirmed */
            confirmed: boolean;
            decision: components["schemas"]["SettlementDecision"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** SnapshotReconciliationView */
        SnapshotReconciliationView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            cash_movement: components["schemas"]["MoneyValue"] | null;
            /** Closing Id */
            closing_id: string | null;
            observed_delta: components["schemas"]["MoneyValue"] | null;
            /** Opening Id */
            opening_id: string | null;
            /**
             * Status
             * @enum {string}
             */
            status: "matched" | "mismatch" | "not_comparable";
            /** Warnings */
            warnings: string[];
        };
        /** SourceHistory */
        SourceHistory: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["TransactionView"][];
            /** Offset */
            offset: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** SourceRightsDecision */
        SourceRightsDecision: {
            /** Active */
            active: boolean;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Start
             * Format: date
             */
            start: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** SourceRightsState */
        SourceRightsState: {
            /** Active */
            active: boolean;
            /**
             * Customer Id
             * Format: uuid
             */
            customer_id: string;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Environment
             * @constant
             */
            environment: "synthetic";
            /**
             * Provider
             * @constant
             */
            provider: "mock";
            /**
             * Purpose
             * @constant
             */
            purpose: "customer_financial_analysis";
            /** Revision */
            revision: number;
            /**
             * Start
             * Format: date
             */
            start: string;
            /** Workspace Ids */
            workspace_ids: string[];
        };
        /** SpendingAmountsView */
        SpendingAmountsView: {
            /** Allocation Count */
            allocation_count: number;
            gross: components["schemas"]["MoneyValue"];
            net: components["schemas"]["MoneyValue"];
            /** Purchase Count */
            purchase_count: number;
            /** Refund Count */
            refund_count: number;
            refunds: components["schemas"]["MoneyValue"];
            /** Transaction Count */
            transaction_count: number;
            /** Transaction Ids */
            transaction_ids: string[];
            typical_gross: components["schemas"]["ExactMedianView"] | null;
        };
        /** SpendingBucketView */
        SpendingBucketView: {
            amounts: components["schemas"]["SpendingAmountsView"];
            /**
             * Dimension
             * @enum {string}
             */
            dimension: "category" | "subcategory" | "merchant" | "period" | "source_workspace" | "purpose";
            /** End Exclusive */
            end_exclusive: string | null;
            /** Key */
            key: string;
            /** Purpose */
            purpose: string | null;
            /** Start */
            start: string | null;
            unresolved: components["schemas"]["DirectionalActivityView"] | null;
            /** Workspace Id */
            workspace_id: string | null;
        };
        /** SpendingGroupView */
        SpendingGroupView: {
            /** Buckets */
            buckets: components["schemas"]["SpendingBucketView"][];
            /** Comparison Eligible */
            comparison_eligible: boolean;
            complete: components["schemas"]["SpendingAmountsView"] | null;
            /**
             * Coverage
             * @enum {string}
             */
            coverage: "observed_subset" | "complete_selected_period";
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** Missing Requirements */
            missing_requirements: string[];
            observed: components["schemas"]["SpendingAmountsView"] | null;
            pending: components["schemas"]["DirectionalActivityView"] | null;
            /**
             * Status
             * @enum {string}
             */
            status: "ready" | "ready_with_warnings" | "not_ready" | "unknown";
            unresolved: components["schemas"]["DirectionalActivityView"] | null;
            /** Warnings */
            warnings: string[];
        };
        /** SpendingReportView */
        SpendingReportView: {
            /** Groups */
            groups: components["schemas"]["SpendingGroupView"][];
            request: components["schemas"]["SpendingRequestView"];
            /** Rule Version */
            rule_version: string;
        };
        /** SpendingRequestView */
        SpendingRequestView: {
            /**
             * Basis
             * @enum {string}
             */
            basis: "account_activity" | "economic_purpose";
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /**
             * Period
             * @enum {string}
             */
            period: "day" | "week" | "month";
            /** Purpose Workspaces */
            purpose_workspaces: string[] | null;
            /** Purposes */
            purposes: ("personal" | "business" | "unknown")[] | null;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** SpendingResponse */
        SpendingResponse: {
            /** Authority Revision */
            authority_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            report: components["schemas"]["SpendingReportView"];
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
            /** Source Revision */
            source_revision: string;
        };
        /** StaffAuditItem */
        StaffAuditItem: {
            /** Action */
            action: string;
            /**
             * Actor Id
             * Format: uuid
             */
            actor_id: string;
            /** Customer Id */
            customer_id: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Outcome
             * @enum {string}
             */
            outcome: "allowed" | "denied";
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Revision */
            revision: number | null;
        };
        /** StaffAuditPage */
        StaffAuditPage: {
            /** Items */
            items: components["schemas"]["StaffAuditItem"][];
            /** Next Offset */
            next_offset: number | null;
        };
        /** StaffAuthorityState */
        StaffAuthorityState: {
            agreement: components["schemas"]["AgreementState"] | null;
            source_rights: components["schemas"]["SourceRightsState"] | null;
        };
        /** StaffDocument */
        StaffDocument: {
            /** Content */
            content: string;
            /** Document Digest */
            document_digest: string;
            /** Document Id */
            document_id: string;
            /** Document Version */
            document_version: number;
            /**
             * Purpose
             * @constant
             */
            purpose: "customer_financial_analysis";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** StaffReadPage */
        StaffReadPage: {
            /**
             * Coverage
             * @constant
             */
            coverage: "authorized_selected_scope";
            /** Items */
            items: components["schemas"]["StaffRecord"][];
            /** Next Offset */
            next_offset: number | null;
            /**
             * Purpose
             * @constant
             */
            purpose: "customer_financial_analysis";
            /** Revision */
            revision: string;
            /** Statistics */
            statistics: components["schemas"]["StaffStatistic"][];
            /** Total Count */
            total_count: number;
        };
        /** StaffReadQuery */
        StaffReadQuery: {
            /** Account Id */
            account_id?: string | null;
            /** Customer Id */
            customer_id?: string | null;
            /**
             * End Exclusive
             * Format: date
             */
            end_exclusive: string;
            /** Fields */
            fields: string[];
            /**
             * Kind
             * @enum {string}
             */
            kind: "accounts" | "transactions";
            /**
             * Limit
             * @default 25
             */
            limit: number;
            /** Object Id */
            object_id?: string | null;
            /**
             * Offset
             * @default 0
             */
            offset: number;
            /** Search */
            search?: string | null;
            /**
             * Start
             * Format: date
             */
            start: string;
        };
        /** StaffRecord */
        StaffRecord: {
            /** Account Id */
            account_id?: string | null;
            /** Account Type */
            account_type?: string | null;
            /** Amount Minor */
            amount_minor?: string | null;
            available?: components["schemas"]["MoneyValue"] | null;
            /** Currency */
            currency?: ("USD" | "EUR") | null;
            /** Currency Exponent */
            currency_exponent?: 2 | null;
            current?: components["schemas"]["MoneyValue"] | null;
            /**
             * Customer Id
             * Format: uuid
             */
            customer_id: string;
            /** Date */
            date?: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Label */
            label?: string | null;
            /** Merchant */
            merchant?: string | null;
            /** Observed At */
            observed_at?: string | null;
            /** Status */
            status?: ("pending" | "posted" | "removed") | null;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** StaffStatistic */
        StaffStatistic: {
            /** Amount Minor */
            amount_minor: string;
            /** Count */
            count: number;
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
        };
        /** StageReceipt */
        StageReceipt: {
            /**
             * Name
             * @enum {string}
             */
            name: "processing" | "local" | "external" | "backup";
            /**
             * Reason
             * @enum {string}
             */
            reason: "queued" | "processing_blocked" | "working" | "verified" | "no_external_source" | "external_not_activated" | "backup_confirmation_required" | "scope_conflict" | "authority_changed" | "storage_unavailable" | "retry_required" | "expired" | "limit_exceeded" | "none";
            /**
             * State
             * @enum {string}
             */
            state: "pending" | "running" | "confirmed" | "not_applicable" | "manual_action" | "failed";
        };
        /** Start */
        Start: {
            /** Confirmed */
            confirmed: boolean;
            /**
             * Consent Version
             * @constant
             */
            consent_version: "phase0-synthetic-v1";
            /** Nonce */
            nonce: string;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /**
         * TechnicalStatus
         * @description Last API readiness observations and cumulative in-process denial presence.
         */
        TechnicalStatus: {
            /**
             * Broker
             * @default unknown
             * @constant
             */
            broker: "unknown";
            /**
             * Cache
             * @enum {string}
             */
            cache: "ready" | "unavailable" | "stale" | "unknown";
            /**
             * Database
             * @enum {string}
             */
            database: "ready" | "unavailable" | "stale" | "unknown";
            /**
             * Environment
             * @default development
             * @constant
             */
            environment: "development";
            /**
             * Identity
             * @enum {string}
             */
            identity: "ready" | "unavailable" | "stale" | "unknown";
            /**
             * Privacy
             * @enum {string}
             */
            privacy: "ready" | "unavailable" | "stale" | "unknown";
            /**
             * Process Budget Denials
             * @enum {string}
             */
            process_budget_denials: "observed" | "unknown";
            /**
             * Service
             * @default api
             * @constant
             */
            service: "api";
            /**
             * Worker
             * @default unknown
             * @constant
             */
            worker: "unknown";
        };
        /** TechnicalTenant */
        TechnicalTenant: {
            /** Display Name */
            display_name: string;
            /**
             * Status
             * @enum {string}
             */
            status: "draft" | "active" | "suspended" | "archived";
            /**
             * Technical Condition
             * @enum {string}
             */
            technical_condition: "healthy" | "failing" | "unknown";
        };
        /** TenantCapabilities */
        TenantCapabilities: {
            /** Customer Registration */
            customer_registration: boolean;
            /** Dashboard Analytics */
            dashboard_analytics: boolean;
        };
        /** TenantConfiguration */
        TenantConfiguration: {
            brand: components["schemas"]["BrandSettings"];
            /** Features */
            features: {
                [key: string]: boolean;
            };
            /** Membership Version */
            membership_version: number;
            /** Settings Version */
            settings_version: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /** Tenant Version */
            tenant_version: number;
        };
        /** TenantList */
        TenantList: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["TenantSummary"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
        };
        /** TenantMember */
        TenantMember: {
            /** Active */
            active: boolean;
            /**
             * Role
             * @enum {string}
             */
            role: "tenant_user" | "tenant_admin";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Version */
            version: number;
        };
        /** TenantMemberAudit */
        TenantMemberAudit: {
            /** Active */
            active: boolean;
            /**
             * Actor Id
             * Format: uuid
             */
            actor_id: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Previous Active */
            previous_active: boolean;
            /**
             * Previous Role
             * @enum {string}
             */
            previous_role: "tenant_user" | "tenant_admin";
            /** Previous Version */
            previous_version: number;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /**
             * Role
             * @enum {string}
             */
            role: "tenant_user" | "tenant_admin";
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Version */
            version: number;
        };
        /** TenantMemberAuditPage */
        TenantMemberAuditPage: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["TenantMemberAudit"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** TenantMemberPage */
        TenantMemberPage: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["TenantMember"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** TenantMemberUpdate */
        TenantMemberUpdate: {
            /** Active */
            active: boolean;
            /** Expected Version */
            expected_version: number;
            /**
             * Idempotency Key
             * Format: uuid
             */
            idempotency_key: string;
            /**
             * Role
             * @enum {string}
             */
            role: "tenant_user" | "tenant_admin";
        };
        /** TenantMetrics */
        TenantMetrics: {
            /** Accounts */
            accounts: number;
            /** Active 7D */
            active_7d: number;
            /** Active 30D */
            active_30d: number;
            /** Business */
            business: number;
            /** Cancel */
            cancel: number;
            /** Clients */
            clients: number;
            /** Connected */
            connected: number;
            /** Departed Clients */
            departed_clients: number;
            /** Error */
            error: number;
            /** Fresh */
            fresh: number;
            /** Mixed */
            mixed: number;
            /** New Clients */
            new_clients: number;
            /** Onboarded */
            onboarded: number;
            /** Personal */
            personal: number;
            /** Previous Clients */
            previous_clients: number;
            /** Previous Departed Clients */
            previous_departed_clients: number;
            /** Previous New Clients */
            previous_new_clients: number;
            /** Success */
            success: number;
            /** Unknown Usage */
            unknown_usage: number;
        };
        /** TenantSelection */
        TenantSelection: {
            /** Session Generation */
            session_generation: string;
            /** Tenant Id */
            tenant_id: string | null;
        };
        /** TenantStatistics */
        TenantStatistics: {
            /** As Of */
            as_of: string | null;
            /**
             * Definition
             * @constant
             */
            definition: "synthetic-v1";
            metrics: components["schemas"]["TenantMetrics"] | null;
            /**
             * Source
             * @constant
             */
            source: "mock";
            /**
             * State
             * @enum {string}
             */
            state: "ready" | "suppressed" | "stale" | "unavailable" | "unknown" | "partial";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
        };
        /** TenantSummary */
        TenantSummary: {
            /** Display Name */
            display_name: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Membership Version */
            membership_version: number;
            /**
             * Role
             * @enum {string}
             */
            role: "tenant_user" | "tenant_admin";
            /** Slug */
            slug: string;
            /** Tenant Version */
            tenant_version: number;
        };
        /** TransactionDetail */
        TransactionDetail: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            active_allocations: components["schemas"]["AllocationView"] | null;
            /** Allocation Revision */
            allocation_revision: number;
            /**
             * Allocation State
             * @enum {string}
             */
            allocation_state: "unresolved" | "finalized" | "needs_review";
            amount: components["schemas"]["MoneyValue"];
            classification: components["schemas"]["ClassificationView"] | null;
            /** Classification Revision */
            classification_revision: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Merchant Name */
            merchant_name: string | null;
            /** Provider Category */
            provider_category: string | null;
            source_amount: components["schemas"]["MoneyValue"];
            /** Source Revision */
            source_revision: number;
            /**
             * Source Sign
             * @enum {string}
             */
            source_sign: "debit_negative" | "debit_positive";
            /**
             * Source Workspace Id
             * Format: uuid
             */
            source_workspace_id: string;
            /**
             * Status
             * @enum {string}
             */
            status: "pending" | "posted" | "removed";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Transaction Date
             * Format: date
             */
            transaction_date: string;
        };
        /** TransactionView */
        TransactionView: {
            /**
             * Account Id
             * Format: uuid
             */
            account_id: string;
            /** Allocation Revision */
            allocation_revision: number;
            /**
             * Allocation State
             * @enum {string}
             */
            allocation_state: "unresolved" | "finalized" | "needs_review";
            amount: components["schemas"]["MoneyValue"];
            /** Classification Revision */
            classification_revision: number;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Merchant Name */
            merchant_name: string | null;
            /** Provider Category */
            provider_category: string | null;
            source_amount: components["schemas"]["MoneyValue"];
            /** Source Revision */
            source_revision: number;
            /**
             * Source Sign
             * @enum {string}
             */
            source_sign: "debit_negative" | "debit_positive";
            /**
             * Source Workspace Id
             * Format: uuid
             */
            source_workspace_id: string;
            /**
             * Status
             * @enum {string}
             */
            status: "pending" | "posted" | "removed";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Transaction Date
             * Format: date
             */
            transaction_date: string;
        };
        /** TrendGroupView */
        TrendGroupView: {
            /** Contributors */
            contributors: components["schemas"]["ContributorView"][];
            /**
             * Currency
             * @enum {string}
             */
            currency: "USD" | "EUR";
            /**
             * Currency Exponent
             * @constant
             */
            currency_exponent: 2;
            /** Metrics */
            metrics: components["schemas"]["MetricComparisonView"][];
            /** Warnings */
            warnings: string[];
        };
        /** TrendReportView */
        TrendReportView: {
            /** Groups */
            groups: components["schemas"]["TrendGroupView"][];
            periods: components["schemas"]["PeriodPairView"];
            /** Rule Version */
            rule_version: string;
            /** Warnings */
            warnings: string[];
        };
        /** TrendsRequest */
        TrendsRequest: {
            /**
             * Mode
             * @default custom
             * @enum {string}
             */
            mode: "equal_elapsed" | "full_months" | "custom";
            /**
             * Previous End Exclusive
             * Format: date
             */
            previous_end_exclusive: string;
            /**
             * Previous Start
             * Format: date
             */
            previous_start: string;
            query: components["schemas"]["AnalyticsQuery"];
        };
        /** TrendsResponse */
        TrendsResponse: {
            /** Authority Revision */
            authority_revision: string;
            /** Current Revision */
            current_revision: string;
            /** Current Source Revision */
            current_source_revision: string;
            /**
             * Evaluated At
             * Format: date-time
             */
            evaluated_at: string;
            previous_query: components["schemas"]["AnalyticsQuery"];
            /** Previous Revision */
            previous_revision: string;
            /** Previous Scope Key */
            previous_scope_key: string;
            /** Previous Source Revision */
            previous_source_revision: string;
            report: components["schemas"]["TrendReportView"];
            /** Revision */
            revision: string;
            /** Rule Version */
            rule_version: string;
            /** Scope Key */
            scope_key: string;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
        /** VerifiedAccount */
        VerifiedAccount: {
            /** Currency */
            currency: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "checking" | "credit_card";
        };
        /** Workspace */
        Workspace: {
            business?: components["schemas"]["BusinessEntity"] | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /**
             * Role
             * @constant
             */
            role: "Owner";
            /**
             * Tenant Id
             * Format: uuid
             */
            tenant_id: string;
            /**
             * Type
             * @enum {string}
             */
            type: "personal" | "household" | "business";
            /** Version */
            version: number;
        };
        /** WorkspaceCreate */
        WorkspaceCreate: {
            business?: components["schemas"]["BusinessInput"] | null;
            /** Name */
            name: string;
            /**
             * Type
             * @enum {string}
             */
            type: "personal" | "household" | "business";
        };
        /** WorkspaceCreatePair */
        WorkspaceCreatePair: {
            business: components["schemas"]["WorkspaceCreate"];
            personal: components["schemas"]["WorkspaceCreate"];
        };
        /** WorkspaceList */
        WorkspaceList: {
            /** Has More */
            has_more: boolean;
            /** Items */
            items: components["schemas"]["Workspace"][];
            /** Limit */
            limit: number;
            /** Offset */
            offset: number;
        };
        /** WorkspacePatch */
        WorkspacePatch: {
            business?: components["schemas"]["BusinessPatch"] | null;
            /** Name */
            name?: string | null;
            /** Version */
            version: number;
        };
        /** WorkspacePrivacyScope */
        WorkspacePrivacyScope: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "workspace";
            /**
             * Workspace Id
             * Format: uuid
             */
            workspace_id: string;
        };
        /** WriteDecision */
        WriteDecision: {
            /**
             * Confirmed
             * @default true
             */
            confirmed: boolean;
            /** Evidence Revision */
            evidence_revision: string;
            /** Expected Revision */
            expected_revision: number;
            /**
             * Request Id
             * Format: uuid
             */
            request_id: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    oidc_callback: {
        parameters: {
            query?: {
                code?: string;
                state?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            307: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    browser_authentication_entry: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserEntry"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    oidc_login: {
        parameters: {
            query?: {
                mode?: "login" | "register";
                return_to?: string;
                tenant?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            307: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    browser_logout: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LogoutResponse"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    browser_session: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserSession"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    select_browser_tenant: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TenantSelection"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BrowserSession"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    discover_verified_accounts: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DiscoverAccounts"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DiscoveryResult"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_financial_accounts: {
        parameters: {
            query?: {
                limit?: number;
                mode?: "workspace" | "unified";
                offset?: number;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountView"][];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_financial_account: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                account_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_balance_observations: {
        parameters: {
            query?: {
                limit?: number;
                mode?: "workspace" | "unified";
                offset?: number;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                account_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BalanceView"][];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_account_designation: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                account_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DesignationView"] | null;
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    designate_account_usage: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                account_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DesignationWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DesignationView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_balances: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OwnerRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BalanceResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_cashflow: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FlowRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CashflowResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_metric_evidence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OwnerMetricEvidenceRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OwnerMetricEvidenceResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    page_owner_analytics_evidence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OwnerPageRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OwnerEvidencePage"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    resolve_owner_analytics_evidence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OwnerEvidenceRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FinancialRecord"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    dismiss_owner_insight: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InsightDismissWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InsightResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    feedback_owner_insight: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InsightFeedbackWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InsightResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    history_owner_insight: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["HistoryRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DecisionHistoryResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    page_owner_insights: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PageRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InsightPageResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_insight: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InsightResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    refresh_owner_insights: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InsightRefresh"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InsightsRefreshResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_liquidity: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LiquidityRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LiquidityResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_occurrence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanningOccurrenceView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    settle_owner_occurrence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SettlementWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanningOccurrenceView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    write_owner_occurrence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OccurrenceWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanningOccurrenceView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_planning_calendar: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanningCalendarResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    history_owner_plan: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["HistoryRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DecisionHistoryResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_owner_plans: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OwnerRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanView"][];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    prepare_owner_plan: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlanPrepare"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanProof"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_plan: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    write_owner_plan: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlanWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlanView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_readiness: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReadinessRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadinessResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    history_owner_recurring: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["HistoryRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DecisionHistoryResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    page_owner_recurring: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PageRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecurringPageResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_recurring: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecurringSeriesResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    refresh_owner_recurring: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ExplicitRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecurringRefreshResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    review_owner_recurring: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SeriesWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecurringSeriesResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    page_owner_relationships: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RelationshipPageRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RelationshipPageResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    prepare_owner_relationship: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RelationshipPrepareRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RelationshipProof"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    propose_owner_relationship: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RelationshipProposeRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RelationshipResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_relationship: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RelationshipObjectRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RelationshipResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    review_owner_relationship: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RelationshipReviewRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RelationshipResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_spending: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FlowRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SpendingResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_owner_trends: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TrendsRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TrendsResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    page_recipient_analytics_evidence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RecipientEvidencePageRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecipientEvidencePage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    resolve_recipient_analytics_evidence: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RecipientEvidenceResolveRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BusinessProjection"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_recipient_analytics_summary: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RecipientQuery"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecipientSummaryResponse"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_visible_business_projections: {
        parameters: {
            query: {
                business_id: string;
                limit?: number;
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BusinessProjectionPage"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_visible_business_projection: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                projection_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BusinessProjection"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_source_lifecycles: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
                workspace_id?: string | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LifecycleView"][];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_source_lifecycle: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LifecycleView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    check_mock_connection: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LifecycleView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    disconnect_local_source: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LifecycleAction"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DisconnectReceipt"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    request_source_refresh: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LifecycleAction"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RefreshFeedback"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    launch_scoped_source_repair: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RepairStart"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MockRepairView"] | components["schemas"]["SandboxRepairLaunch"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    cancel_source_repair: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    verify_source_repair: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
                connection_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"] | components["schemas"]["SandboxCallback"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MockRepairView"] | components["schemas"]["SandboxView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    start_synthetic_connector: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Start"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Attempt"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    cancel_connector_attempt: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    verify_connector_callback: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Callback"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Attempt"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_scoped_connector_attempt: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Attempt"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    sandbox_connector_availability: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SandboxAvailability"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    launch_quiltt_sandbox_connector: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SandboxStart"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SandboxLaunch"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    cancel_quiltt_sandbox_connector: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    verify_quiltt_sandbox_connector: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SandboxCallback"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SandboxView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    quiltt_sandbox_connector_status: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                attempt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttemptProof"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SandboxView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_scoped_consents: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConsentList"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    grant_scoped_consent: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConsentGrant"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Consent"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    revoke_scoped_consent: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                consent_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_customer_enrollment_documents: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnrollmentDocuments"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    join_customer_tenant: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["JoinRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnrollmentView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_customer_enrollment_status: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnrollmentView"] | null;
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_dashboard_presets: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DashboardPresetView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    change_dashboard_presets: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DashboardPresetChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DashboardPresetResult"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_dashboard_navigation: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DashboardNavigation"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    save_dashboard_navigation: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DashboardNavigationChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DashboardNavigation"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    activate_synthetic_demo: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DemoConfig"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DemoReceipt"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_current_synthetic_demo: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DemoCurrent"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_synthetic_demo_profiles: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DemoProfile"][];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    reset_synthetic_demo: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DemoReset"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    financial_category_catalogue: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CategoryCatalogue"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    evaluate_local_data_quality: {
        parameters: {
            query: {
                balance_max_age_hours: number;
                capability?: "account_overview" | "spending_breakdown" | "business_expense_review";
                end: string;
                mode?: "workspace" | "unified";
                start: string;
                transaction_max_age_hours: number;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QualityEvaluation"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    browse_local_transactions: {
        parameters: {
            query?: {
                account_id?: string | null;
                bank_status?: ("pending" | "posted" | "removed") | null;
                category?: string | null;
                category_state?: ("confirmed" | "suggested" | "unknown") | null;
                cursor?: string | null;
                end?: string | null;
                enrichment_status?: ("pending" | "partial" | "complete" | "not_applicable" | "unsupported" | "failed" | "unknown") | null;
                limit?: number;
                mode?: "workspace" | "unified";
                needs_review?: boolean | null;
                purpose?: ("personal" | "business" | "mixed" | "transfer" | "unknown") | null;
                search?: string;
                start?: string | null;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HistoryPage"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_local_transaction: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                identity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FinancialRecord"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    confirm_stable_category: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                identity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CategoryConfirmation"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FinancialRecord"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_local_bank_history: {
        parameters: {
            query?: {
                limit?: number;
                mode?: "workspace" | "unified";
                offset?: number;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                identity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceHistory"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    confirm_transaction_purpose: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                identity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurposeConfirmation"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FinancialRecord"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    create_manual_account: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ManualAccountCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountView"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    confirm_manual_csv: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CsvConfirmRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CsvImportReceipt"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    preview_manual_csv: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CsvPreviewRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CsvPreview"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    api_metadata: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiMetadata"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_incident_queue: {
        parameters: {
            query?: {
                tenant_id?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IncidentQueue"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    change_incident: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["IncidentChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Incident"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_technical_status: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TechnicalStatus"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_technical_tenant: {
        parameters: {
            query: {
                tenant_id: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TechnicalTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_tenant_statistics: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantStatistics"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_organization_activity: {
        parameters: {
            query?: {
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationActivity"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_organization_invitations: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationInvitations"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    manage_organization_invitation: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["IssueOrganizationInvitation"] | components["schemas"]["ChangeOrganizationInvitation"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationInvitation"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    accept_organization_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AcceptOrganizationInvitation"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AcceptedOrganization"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    organization_invitation_inbox: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationInvitationInbox"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_organization_settings: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationSettings"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    change_organization_settings: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OrganizationSettingsChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationSettings"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    first_admin_inbox: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FirstAdminInbox"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    accept_first_admin_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                invitation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FirstAdminAccept"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_management_context: {
        parameters: {
            query: {
                capability: "registry_read" | "tenant_lifecycle" | "first_admin_bootstrap" | "configuration_publish";
                scope_kind: "platform" | "tenant";
                tenant_id?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ManagementProof"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_platform_preferences: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformPreferences"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    save_platform_preferences: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SavePlatformPreferences"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformPreferences"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_platform_tenants: {
        parameters: {
            query?: {
                offset?: number;
                q?: string;
                sort?: "name" | "newest";
                status?: "all" | "draft" | "active" | "suspended" | "archived";
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenantPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    create_platform_tenant: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlatformTenantCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_platform_tenant: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    issue_first_admin_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FirstAdminIssue"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    revoke_first_admin_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FirstAdminRevoke"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    publish_tenant_brand: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BrandPublish"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PublicationView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_current_brand_publication: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PublicationView"] | null;
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_tenant_configuration: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PublicationConfiguration"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    change_tenant_configuration: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConfigurationChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConfigurationResult"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    change_platform_tenant_lifecycle: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlatformLifecycleChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PlatformTenant"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    portal_projects: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
        };
    };
    portal_attachment_download: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                attachment: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_attachment_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                attachment: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_feedback_export: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_members: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_membership_change: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectMember"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_notes: {
        parameters: {
            query?: {
                author?: string | null;
                kind?: ("general_note" | "customer_feedback" | "feature_request" | "question" | "bug_report" | "design_suggestion" | "implementation_note" | "decision_proposal") | null;
                offset?: number;
                status?: ("new" | "under_review" | "accepted_for_planning" | "rejected" | "resolved" | "archived") | null;
                target?: string | null;
            };
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_note_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NewNote"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_note_delete: {
        parameters: {
            query: {
                version: number;
            };
            header?: never;
            path: {
                note: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_note_edit: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EditNote"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_attachment_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_attachment_upload: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_note_history: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                note: string;
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    portal_progress: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                project: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    current_privacy_action: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadyPrivacyAction"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    authorize_privacy_action: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AuthorizeAction"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AuthorizationRedirect"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_privacy_jobs: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PrivacyJobPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    request_privacy_job: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PrivacyAction"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PrivacyJob"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_privacy_job: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                job_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PrivacyJob"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    retry_privacy_job_delivery: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                job_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PrivacyJob"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    download_privacy_export: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                job_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/x-ndjson": string;
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_published_tenant_entry: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PublicBrandView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    query_staff_analysis_accounts: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StaffReadQuery"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StaffReadPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    decide_sandbox_staff_analysis_agreement: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AgreementDecision"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AgreementState"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_own_staff_analysis_audit: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StaffAuditPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_own_staff_analysis_authority: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StaffAuthorityState"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    decide_sandbox_staff_analysis_delegation: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DelegationDecision"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DelegationState"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    read_sandbox_staff_analysis_document: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StaffDocument"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    decide_sandbox_staff_analysis_source_rights: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SourceRightsDecision"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceRightsState"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    query_staff_analysis_transactions: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StaffReadQuery"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StaffReadPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_cash_summary: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CashSummary"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_eligible_tenants: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantList"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    issue_customer_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InvitationIssue"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InvitationView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    revoke_customer_invitation: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                invitation_id: string;
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InvitationRevoke"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InvitationView"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_customer_enrollment_requests: {
        parameters: {
            query?: {
                offset?: number;
            };
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewPage"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    review_customer_enrollment_request: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewDecision"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewItem"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_tenant_members: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantMemberPage"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_tenant_member: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantMember"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    update_tenant_member: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tenant_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TenantMemberUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantMember"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_tenant_member_changes: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantMemberAuditPage"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_tenant_configuration: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required browser session generation; stale proof returns409. */
                "X-Session-Generation"?: string | null;
                /** @description Required active tenant selector; absent/mismatched scope returns404. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                tenant_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TenantConfiguration"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_financial_transactions: {
        parameters: {
            query?: {
                limit?: number;
                mode?: "workspace" | "unified";
                offset?: number;
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TransactionView"][];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_financial_transaction: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                transaction_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TransactionDetail"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    finalize_transaction_allocations: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                transaction_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AllocationWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TransactionDetail"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    classify_transaction: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                transaction_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ClassificationWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TransactionDetail"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    current_user: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Principal"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_presentation_preference: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PresentationPreference"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    set_presentation_preference: {
        parameters: {
            query?: never;
            header: {
                "x-preference-principal": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PresentationChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PresentationPreference"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_workspaces: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["WorkspaceList"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    create_workspace: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Workspace"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_workspace: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Workspace"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    patch_workspace: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspacePatch"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Workspace"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    create_workspace_pair: {
        parameters: {
            query?: never;
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceCreatePair"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Workspace"][];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    resolve_workspace_scope: {
        parameters: {
            query?: {
                mode?: "workspace" | "unified";
                workspace_id?: string[] | null;
            };
            header?: {
                /** @description Required current browser generation. */
                "X-Session-Generation"?: string | null;
                /** @description Required active organization selector. */
                "X-Tenant-Id"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ScopeResponse"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    health: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    readiness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadyResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    quiltt_webhook_webhooks_v1_quiltt__endpoint_id__post: {
        parameters: {
            query?: never;
            header: {
                "Quiltt-Signature": string;
                "Quiltt-Timestamp": string;
            };
            path: {
                endpoint_id: string;
            };
            cookie?: never;
        };
        /** @description Exact provider JSON bytes, at most256KiB; at most100 events. Never reserialize for signature verification. */
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unsupported Media Type */
            415: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
}
