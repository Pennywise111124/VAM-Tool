<template>
  <div :class="prefixCls" class="vam-catalog" v-loading="loadingRef">
    <ScrollContainer ref="scrollRef">
      <OntologyCard :cardList="cardList" @create="handleCreate">
        <Input
          autocomplete="off"
          aria-label="Search label classes"
          size="large"
          v-model:value="searchValue"
          :placeholder="t('common.searchText')"
        >
          <template #suffix>
            <Icon icon="ant-design:search-outlined" style="color: #5c5c61" size="16" />
          </template>
        </Input>
      </OntologyCard>
      <div v-if="!loadingRef && !cardList.length" class="catalog-empty">No label classes found.</div>
    </ScrollContainer>
    <CreateModal @register="register" @success="handleRefresh" />
  </div>
</template>
<script lang="ts" setup>
  import { watch, ref, onMounted, provide } from 'vue';
  // 工具
  import { useDesign } from '/@/hooks/web/useDesign';
  import { useI18n } from '/@/hooks/web/useI18n';
  // 组件
  import { Input } from 'ant-design-vue';
  import Icon from '/@/components/Icon';
  import OntologyCard from './components/OntologyCard.vue';
  import { useModal } from '/@/components/Modal';
  import CreateModal from './components/CreateModal.vue';
  import { ScrollContainer, ScrollActionType } from '/@/components/Container/index';
  import { handleScroll } from '/@/utils/business/scrollListener';
  // 接口
  import { getOntologyApi } from '/@/api/business/ontology';
  import { OntologyListItem } from '/@/api/business/model/ontologyModel';

  const { prefixCls } = useDesign('ontologyCenter');
  const { t } = useI18n();
  const loadingRef = ref<boolean>(false);
  let cardList = ref<OntologyListItem[]>([]);
  const total = ref<number>(0);
  const pageNo = ref<number>(1);

  const scrollRef = ref<Nullable<ScrollActionType>>(null);
  onMounted(() => {
    handleScroll(scrollRef, () => {
      if (total.value > cardList.value.length && !loadingRef.value) {
        getOntologyList(true);
      }
    });
    getOntologyList();
  });

  // 获取列表
  // Answers to an older search are left out. They may arrive after the new ones.
  let asked = 0;
  const getOntologyList = async (isConcat = false) => {
    const mine = isConcat ? asked : ++asked;
    // A page that fails is asked for again, so it counts only once it is here.
    const wanted = isConcat ? pageNo.value + 1 : 1;
    loadingRef.value = true;

    if (!isConcat) {
      pageNo.value = 1;
      cardList.value = [];
    }
    try {
      const res = await getOntologyApi({
        pageNo: wanted,
        pageSize: 30,
        name: searchValue.value,
      });
      if (mine !== asked) return;
      pageNo.value = wanted;
      cardList.value = cardList.value.concat(res.list);
      total.value = res.total;
    } catch (error: any) {
      if (mine !== asked) return;
      if (!isConcat) cardList.value = [];
      if (!isConcat) total.value = 0;
      // createMessage.error(String(error));g
    }
    loadingRef.value = false;
  };

  // 搜索事件
  const searchValue = ref('');
  let timeout;
  watch(searchValue, () => {
    asked++;
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      getOntologyList();
    }, 400);
  });
  // 刷新列表
  const handleRefresh = () => {
    searchValue.value = '';
    getOntologyList();
  };
  provide('handleRefresh', handleRefresh);

  // 新增事件
  const [register, { openModal }] = useModal();
  const handleCreate = () => {
    openModal(true, {});
  };
</script>
<style lang="less" src="../../datasets/datasetList/catalog.less"></style>
<style scoped>
  .vam-catalog { position: relative; }
  .catalog-empty { max-width: 1240px; margin: auto; }
</style>
