<#import "template.ftl" as layout>
<@layout.registrationLayout displayInfo=false displayMessage=false; section>
  <#if section == "header">
    <#if fcBrokerStep == "link">Link a test sign-in method<#else>Test account access</#if>
  <#elseif section == "form">
    <p>Isolated test environment. Use synthetic accounts only.</p>
    <#if fcBrokerStep == "start" || fcBrokerStep == "link">
      <#if fcBrokerStep == "link">
        <p>To link the test provider, confirm the local account you want to keep. This signs you out of existing sessions.</p>
      <#else>
        <#if social?? && social.providers??>
          <#list social.providers as provider>
            <#if provider.alias == fcBrokerAlias>
              <p><a id="fc-broker-provider" href="${provider.loginUrl}">Continue with <#if fcBrokerAlias == "owned-google">test Google<#elseif fcBrokerAlias == "owned-facebook">test Facebook<#elseif fcBrokerAlias == "owned-apple">test Apple<#else>test provider</#if></a></p>
            </#if>
          </#list>
        </#if>
        <p>Use your local account to sign in or remove the linked test provider. Removing it signs you out of existing sessions.</p>
      </#if>
      <form id="fc-broker-${fcBrokerStep}" action="${url.loginAction}" method="post" autocomplete="off">
        <p><label for="username">Local username</label>
          <input id="username" name="username" required maxlength="128" autocomplete="off"></p>
        <p><label for="password">Local password</label>
          <input id="password" name="password" type="password" required maxlength="128" autocomplete="off"></p>
        <#if fcBrokerStep == "start">
          <button type="submit" name="action" value="login">Sign in</button>
          <button type="submit" name="action" value="unlink">Remove test provider</button>
        <#else>
          <button type="submit" name="action" value="link">Link test provider</button>
          <button type="submit" name="action" value="cancel" formnovalidate>Cancel</button>
        </#if>
      </form>
    <#elseif fcBrokerStep == "changed">
      <p id="fc-broker-changed" role="status">Sign-in methods updated. Return to the app and sign in again.</p>
    <#elseif fcBrokerStep == "cancelled">
      <p id="fc-broker-cancelled" role="status">Link cancelled. Return to the app to start again.</p>
    <#else>
      <p id="fc-broker-error" role="alert">We couldn't verify this request. Return to the app to start again.</p>
    </#if>
  </#if>
</@layout.registrationLayout>
