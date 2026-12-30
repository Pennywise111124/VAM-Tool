<template>
  <div :class="prefixCls" class="vam-login">
    <aside class="vam-intro">
      <img :src="logoImg" width="120" alt="VAM" />
      <div>
        <h1>Image and LiDAR annotation</h1>
        <p>From the first frame to accepted labels.</p>
      </div>
      <svg viewBox="0 0 620 347" aria-hidden="true" fill="none">
        <defs>
          <pattern id="scanDots" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1.15" fill="#a2eafa"/></pattern>
          <g id="vehicle">
            <path d="M0 55L120 0 207 24 85 81Z M0 55V125L85 153 207 94V24 M85 81V153 M0 125L120 69V0 M120 69L207 94" stroke="currentColor" stroke-width="2" fill="currentColor" fill-opacity=".08"/>
            <path fill="url(#scanDots)" d="M8 116V90L41 75 83 35 114 23 169 38 197 69V89L88 140Z"/>
            <path d="M10 93L80 114 196 60 M80 114L88 140 M41 75L110 94 135 57 169 38 M83 35L135 57" stroke="currentColor"/>
            <path stroke="white" stroke-width="4" d="M0 62V55L8 51 M78 79L85 81 92 78 M85 81V90 M78 151L85 153V145 M85 153L92 150 M199 22L207 24V32"/>
          </g>
        </defs>
        <path fill="url(#scanDots)" opacity=".28" d="M0 130L310 0H620V180L260 347H0Z"/>
        <g stroke="#61a7cd" opacity=".48">
          <path v-for="n in 12" :key="n" :d="'M0 '+(n*44-160)+'l620 192'" />
          <path v-for="n in 14" :key="n+12" :d="'M0 '+(n*48-80)+'l620 -290'" />
        </g>
        <path stroke="#67dcca" stroke-width="3" d="M0 233L492 3M236 347L620 167"/>
        <path stroke="#caedff" stroke-width="3" stroke-dasharray="35 21" d="M0 344L620 54"/>
        <use href="#vehicle" x="124" y="97" color="#54f4cd"/>
        <use href="#vehicle" transform="translate(405 90) scale(.72)" color="#86baff"/>
        <g fill="#90ffe3" font-size="15" font-family="monospace">
          <text x="124" y="69">CAR   #01</text><path d="M125 80v58" stroke="#90ffe3" stroke-dasharray="3 4"/>
          <text x="405" y="65" fill="#abcfff">CAR   #02</text><path d="M406 75v48" stroke="#abcfff" stroke-dasharray="3 4"/>
        </g>
      </svg>
    </aside>
    <Component :is="getPage" />
    <ResetPwd />
    <!-- <ForgetPwd /> -->
    <ResetSuccess />
    <TeamBridge />
    <JoinTeam @handleSearchTeam="handleSearchTeam" />
    <JoinTeamConfirm :info="info" />
    <JoinTeamFeed />
    <CreateTeam />
    <CreateTeamFeed />
    <SignUpFeed />
  </div>
</template>
<script lang="ts" setup>
  import { ref, onMounted, computed, unref } from 'vue';
  import SignIn from './SignIn.vue';
  import SignUp from './SignUp.vue';
  import ForgetPwd from './ForgetPwd.vue';
  import ResetPwd from './ResetPwd.vue';
  import ResetSuccess from './ResetSuccess.vue';
  import TeamBridge from './TeamBridge.vue';
  import JoinTeam from './JoinTeam.vue';
  import JoinTeamConfirm from './JoinTeamConfirm.vue';
  import JoinTeamFeed from './JoinTeamFeed.vue';
  import CreateTeam from './CreateTeam.vue';
  import CreateTeamFeed from './CreateTeamFeed.vue';
  import { useDesign } from '/@/hooks/web/useDesign';
  import { LoginStateEnum, useLoginState } from '/@/views/sys/login/useLogin';
  import { getToken } from '/@/utils/auth';
  import { useUserStore } from '/@/store/modules/user';
  import { Team } from '/@/api/business/model/teamModel';
  import { getTeamInfoApi } from '/@/api/business/team';
  import { useGo } from '/@/hooks/web/usePage';
  import { PageEnum } from '/@/enums/pageEnum';
  // import { fetchUser } from '/@/api/sys/user';
  import { useRoute } from 'vue-router';
  import SignUpFeed from './SignUpFeed.vue';
  import { loginErrorType } from './typing';
  // import showImg from '/@/assets/images/show-img.png';
  import logoImg from '/@/assets/images/vam.svg';
  const { query } = useRoute();
  // const { token: tokenStr, teamId, teamName, email } = query;
  const { token: tokenStr, errorType } = query;
  const { setLoginState, getLoginState } = useLoginState();
  const go = useGo();
  const userStore = useUserStore();
  const info = ref<Nullable<Team>>(null);

  onMounted(async () => {
    const token = getToken();
    if (errorType) {
      switch (errorType) {
        case loginErrorType.REGISTERED:
          setLoginState(LoginStateEnum.LOGIN);
          break;
        case loginErrorType.HAS_CHANGE_PASSWORD:
          setLoginState(LoginStateEnum.FORGET_PASSWORD);
          break;
      }
      return;
    }
    if (tokenStr) {
      setLoginState(LoginStateEnum.SIGNUP_FEED);
      return;
    }
    if (!token) {
      // setLoginState(LoginStateEnum.SIGNUP_FEED);
      setLoginState(LoginStateEnum.LOGIN);
    } else {
      await userStore.getUserInfoAction();
      const info = userStore.getUserInfo;
      if (!info) {
        userStore.setToken(undefined);
        userStore.logout(true);
        setLoginState(LoginStateEnum.LOGIN);
      } else {
        go(PageEnum.BASE_HOME);
        // const res = await fetchUser({ id: info?.user?.id || 0 });
        // if (!res.teams || res.teams.length === 0) {
        //   setLoginState(LoginStateEnum.TEAM_BRIDGE);
        // } else if (
        //   res.teams[0].status == TeamStatusEnum.JOINING ||
        //   res.teams[0].status == TeamStatusEnum.PENDING
        // ) {
        //   setLoginState(LoginStateEnum.JOIN_TEAM_FEED);
        // }
      }
    }
  });

  const pageMap = {
    [LoginStateEnum.LOGIN]: SignIn,
    [LoginStateEnum.REGISTER]: SignUp,
    [LoginStateEnum.FORGET_PASSWORD]: ForgetPwd,
  };

  const getPage = computed(() => {
    return pageMap[unref(getLoginState)];
  });

  const handleSearchTeam = async (id, callback) => {
    try {
      info.value = await getTeamInfoApi({ teamId: id });
      callback();
    } catch (e) {
      console.log(e);
    }
  };
  defineProps({
    sessionTimeout: {
      type: Boolean,
    },
  });

  const { prefixCls } = useDesign('login');
</script>
<style lang="less">
  @import url(./index.less);
.vam-login.vam-login {
  font-family: 'Segoe UI', Arial, sans-serif;
  .vam-intro p, .signIn .wrapper *:not(i):not(svg):not(path) {
    font-family: 'Segoe UI', Arial, sans-serif;
  }
  overflow: auto;
  background: #fff;
  .vam-intro {
    width: 53%;
    background: radial-gradient(ellipse at 30% 75%, #135769, transparent 66%), #102841;
    display: flex;
    flex-direction: column;
    justify-content: space-evenly;
    padding: 3% 5%;
    color: #c5dee9;
    font-size: 18px;
    h1 { color: white; font: 650 clamp(28px, 3vw, 52px)/1.35 'Segoe UI', sans-serif; margin: 0 0 12px; }
    svg { width: 100%; max-height: 47vh; }
  }
  .login-wrapper { flex: 1; min-width: 0; height: auto; overflow: auto; }
  .login-wrapper.signIn {
    display: flex;
    .wrapper {
      position: static;
      margin: auto;
      width: 480px;
      max-width: 100%;
      transform: none;
      padding: 32px;
      .logo-title { color:#143148; font: 700 34px/1.3 'Segoe UI', sans-serif; margin-bottom: 12px; }
      .info { font: 15px/1.65 'Segoe UI', sans-serif; color:#506778; margin-bottom: 32px; }
      .link { border:0; padding:0; color:#087568; background:none; font-weight:600; }
      label { color:#18344a; font-weight:600; }
      .ant-btn-primary { background:#087568; border-color:#087568; border-radius:10px; min-height:46px; font-weight:600; }
      .ant-btn-primary:hover { background:#065e54; }
      .ant-input-password { padding: 0 12px; cursor: text; }
      .ant-input-password input { min-height: 44px; }
      .ant-input-affix-wrapper, input.fix-auto-fill { border-radius:9px; min-height:46px; }
    }
  }
  @media(max-width:850px) {
    flex-direction: column;
    .vam-intro { width:100%; padding:22px 32px; }
    .vam-intro svg,.vam-intro div { display:none; }
    .login-wrapper { width:100%; }
    .login-wrapper .wrapper { max-width:100%; }
  }
}
</style>
