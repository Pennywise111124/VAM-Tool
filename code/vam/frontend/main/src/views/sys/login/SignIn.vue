<template>
  <FirstPassword
    v-if="getShow && temporary"
    :account="formData.account"
    :password="formData.password"
    @back="handleBack"
  />
  <div class="login-wrapper signIn" v-else-if="getShow">
    <div class="wrapper">
      <div>
        <div class="logo-title">Log in</div>
        <div class="info">
          Use the account your team lead gave you.
          <button type="button" class="cursor-pointer link" @click="setLoginState(LoginStateEnum.REGISTER)">
            Sign up, if allowed
          </button>
        </div>
        <div v-if="errorType === loginErrorType.REGISTERED" class="description">
          This email already has an account. Log in or reset the password.
        </div>
        <div v-if="getLoginErrorState" class="description inline-flex">
          <div class="mr-2 mt-1">
            <Icon icon="gridicons:info-outline" size="20" color="#AAA" />
          </div>
          <div style="word-spacing: -2px">
            This email already has an account. Log in or reset the password.
          </div>
        </div>
      </div>
      <Form
        labelAlign="left"
        :model="formData"
        :rules="getFormRules"
        ref="formRef"
        layout="vertical"
        :hideRequiredMark="true"
        v-show="getShow"
        @keypress.enter="handleLogin"
      >
        <FormItem
          label="Email"
          name="account"
          class="enter-x"
          :validateStatus="validateError"
          :help="validateHelp"
          validateFirst
        >
          <Input
            autocomplete="username" inputmode="email"
            size="large"
            :disabled="emailVerify"
            v-model:value="formData.account"
            placeholder="Email"
            class="fix-auto-fill"
            @change="handleChange"
          />
        </FormItem>
        <div class="mt-7" @click="focusPassword">
          <FormItem
            name="password"
            label="Password"
            class="enter-x"
            :validateStatus="validatePwdError"
            :help="validatePwdHelp"
          >
            <InputPassword
              size="large"
              autocomplete="current-password" visibilityToggle
              v-model:value="formData.password"
              placeholder="Password"
              @change="handleChange"
            />
          </FormItem>
        </div>

        <FormItem class="box enter-x">
          <Button
            :size="ButtonSize.LG"
            type="primary"
            block
            @click="handleLogin"
            :loading="loading"
          >
            Log in
          </Button>
        </FormItem>
      </Form>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { reactive, ref, unref, computed, onMounted } from 'vue';
  import { Form, Input } from 'ant-design-vue';
  import { ButtonSize } from '/@@/Button/typing';
  import Button from '/@@/Button/index.vue';
  import { useMessage } from '/@/hooks/web/useMessage';
  import { useUserStore } from '/@/store/modules/user';
  import { LoginStateEnum, useLoginState, useFormRules, useFormValid } from './useLogin';
  import Icon from '/@/components/Icon';
  import FirstPassword from './FirstPassword.vue';
  import { getLocalTeamId } from '/@/utils/business/userUtil';
  import { useRoute } from 'vue-router';
  import { loginConfirmApi } from '/@/api/sys/user';
  import { loginErrorType } from './typing';
  const { notification } = useMessage();
  const { setLoginState, getLoginState, getLoginErrorState } = useLoginState();

  function focusPassword(e: MouseEvent) {
    const el = e.target as HTMLElement;
    if (!el.closest('.ant-input-suffix')) el.closest('.ant-input-password')?.querySelector('input')?.focus();
  }
  const formRef = ref();
  const loading = ref(false);
  /** The password is the one a lead has set, so the person chooses another one first */
  const temporary = ref(false);
  function handleBack() {
    temporary.value = false;
    formData.password = '';
  }
  const validateError = ref();
  const validatePwdError = ref();
  const validatePwdHelp = ref();
  const validateHelp = ref();
  const emailVerify = ref<boolean>(false);

  const { getFormRules } = useFormRules();
  const { validForm } = useFormValid(formRef);
  const FormItem = Form.Item;
  const InputPassword = Input.Password;
  const formData = reactive({
    account: '',
    password: '',
  });
  const userStore = useUserStore();
  const { query } = useRoute();
  const { errorType } = query;
  onMounted(() => {
    if (window.sessionStorage.getItem('loginEmail')) {
      formData.account = window.sessionStorage.getItem('loginEmail') as string;
    }
  });

  const getShow = computed(() => unref(getLoginState) === LoginStateEnum.LOGIN);

  async function handleLogin() {
    const data = await validForm();
    if (!data) return;
    try {
      loading.value = true;
      const userInfo = await userStore.login({
        password: data.password,
        username: data.account,
        mode: 'none', //不要默认的错误提示
        teamId: getLocalTeamId() || undefined,
      });
      if (userInfo) {
        notification.success({
          message: 'Logged in',
          description: `Welcome, ${userInfo && userInfo.nickname}`,
          duration: 3,
        });
      }
    } catch (error) {
      // createMessage.error(String(error));
      if ((error as any)?.code === 'PASSWORD_CHANGE_REQUIRED') {
        temporary.value = true;
      } else if (String(error).includes('password')) {
        validatePwdError.value = 'error';
        validatePwdHelp.value = String(error).split(':')[1];
      } else {
        validateError.value = 'error';
        validateHelp.value = String(error).split(':')[1];
      }
    } finally {
      loading.value = false;
    }
  }

  const handleContinue = async () => {
    const data = await validForm();
    if (!data) return;
    window.sessionStorage.setItem('loginEmail', formData.account);
    try {
      await loginConfirmApi({ email: formData.account });
      emailVerify.value = true;
    } catch (error) {
      console.log(error);
      if ((error as unknown as any).message.includes('account')) {
        setLoginState(LoginStateEnum.REGISTER);
      }
    }
  };

  const handleChange = () => {
    validateError.value = undefined;
    validateHelp.value = undefined;
    validatePwdError.value = undefined;
    validatePwdHelp.value = undefined;
  };

  const handleEnter = () => {
    emailVerify.value ? handleLogin() : handleContinue();
  };
</script>
<style lang="less" scoped>
  @import url(./index.less);
</style>
