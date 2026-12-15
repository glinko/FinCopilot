<#import "template.ftl" as layout>
<@layout.registrationLayout displayInfo=false displayMessage=false; section>
  <#if section == "header">
    Test phone access
  <#elseif section == "form">
    <p>Isolated test environment. Use only the supplied synthetic numbers. No real text messages are sent.</p>
    <#if fcError>
      <p id="fc-phone-error" role="alert">We couldn't verify this request. Check your details or start again.</p>
    </#if>
    <#if fcStep == "start">
      <form id="fc-phone-start" action="${url.loginAction}" method="post" autocomplete="off">
        <label for="purpose">What would you like to do?</label>
        <select id="purpose" name="purpose" required>
          <option value="login">Sign in</option>
          <option value="signup">Create an account</option>
          <option value="change">Change my phone number</option>
          <option value="recovery">Reset my password</option>
        </select>
        <p><label for="phone">Test phone number with country code</label>
          <input id="phone" type="tel" name="phone" required maxlength="16" autocomplete="off"></p>
        <p><label for="password">Current password for sign-in or number change</label>
          <input id="password" name="password" type="password" maxlength="128" autocomplete="off"></p>
        <p><label for="replacement">Replacement number for a number change</label>
          <input id="replacement" type="tel" name="replacement" maxlength="16" autocomplete="off"></p>
        <p><label for="recovery">Recovery key for a number change or password reset</label>
          <input id="recovery" type="password" name="recovery" maxlength="43" autocomplete="off"></p>
        <button type="submit">Continue</button>
      </form>
    <#elseif fcStep == "code">
      <form id="fc-phone-code" action="${url.loginAction}" method="post" autocomplete="off">
        <p>If eligible, a six-digit code is available in private capture. It expires within five minutes. To request another, wait at least one minute and start again.</p>
        <label for="code">Verification code</label>
        <input id="code" name="code" inputmode="numeric" required maxlength="6" autocomplete="off">
        <button type="submit">Verify</button>
      </form>
    <#elseif fcStep == "confirm">
      <p>Save your new recovery key securely. This is the only time it is shown. Keep it separate from your password.</p>
      <p><code id="fc-recovery-key">${fcRecoveryKey}</code></p>
      <form id="fc-phone-confirm" action="${url.loginAction}" method="post" autocomplete="off">
        <p><label for="confirmKey">Re-enter the saved recovery key</label>
          <input id="confirmKey" type="password" name="confirmKey" required maxlength="43" autocomplete="off"></p>
        <#if fcNewPassword>
          <p><label for="newPassword">New password (12 to 128 characters)</label>
            <input id="newPassword" type="password" name="newPassword" minlength="12" maxlength="128" required autocomplete="new-password"></p>
        </#if>
        <button type="submit">Confirm</button>
      </form>
    <#elseif fcStep == "changed">
      <p id="fc-phone-changed" role="status">Return to the application and sign in again with your updated details.</p>
    </#if>
  </#if>
</@layout.registrationLayout>
