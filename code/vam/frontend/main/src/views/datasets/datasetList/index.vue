<template>
  <div :class="prefixCls" class="vam-catalog">
    <CreateDatasetModal @register="registerCreateModal" />
    <div class="catalog-tools">
      <Input
        aria-label="Search datasets"
        size="large"
        autocomplete="off"
        v-model:value="name"
        :placeholder="t('business.ontology.searchForm.searchItems')"
      >
        <template #suffix>
          <Icon icon="ant-design:search-outlined" style="color: #5c5c61" size="16" />
        </template>
      </Input>
      <Button type="primary" class="catalog-create" :size="ButtonSize.LG" @click="handleCreate">
        Create
      </Button>
    </div>
    <div class="wrapper">
      <div :class="`${prefixCls}-list`" ref="listPage">
        <div v-show="list.length === 0" class="catalog-empty">No datasets found.</div>
        <ScrollContainer
          :loadMore="loadMore"
          :canload="canload"
          v-show="list.length !== 0"
          ref="scrollRef"
          viewClass="dataset-list-card-scroll"
        >
          <ListCard
            class="listcard"
            v-for="item in list"
            :key="item.id"
            :data="item"
            @fetchList="fetchList"
            @closeCreateModal="closeCreateModal"
          />
        </ScrollContainer>
      </div>
      <div class="sider">
        <div class="custom-item">
          <div class="font-bold custom-label">Sort</div>
          <Select style="flex: 1" aria-label="Sort datasets by" v-model:value="sortField">
            <Select.Option
              v-for="item in datasetListSortOption"
              :key="item.value"
              :value="item.value"
            >
              {{ item.label }}
            </Select.Option>
          </Select>
        </div>
        <div class="custom-item">
          <Radio.Group v-model:value="sortType">
            <Radio v-for="item in SortTypeOption" :key="item.value" :value="item.value">
              <span class="radioText">{{ item.label }}</span>
            </Radio>
          </Radio.Group>
        </div>
        <div class="filter">
          <div class="flex justify-between mb-2 font-bold">
            <div>Filter</div>
            <button type="button" aria-label="Reset filters" title="Reset filters" @click="resetFilter">
              <SvgIcon name="reload" />
            </button>
          </div>
          <CollContainer icon="mdi:calendar-month" title="Created date">
            <DatePicker v-model:start="start" v-model:end="end" />
          </CollContainer>
          <CollContainer icon="ic:sharp-abc" title="Type">
            <CustomRadio :options="typeFilter" v-model:type="type" />
          </CollContainer>
        </div>
      </div>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import { ref, provide, reactive, watch, onMounted, unref, watchEffect } from 'vue';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { useDesign } from '/@/hooks/web/useDesign';
  import { Button, ButtonSize } from '/@@/Button';
  import { Input, Select, Radio } from 'ant-design-vue';
  import { datasetListApi } from '/@/api/business/dataset';
  import {
    DatasetListItem,
    DatasetListGetResultModel,
    SortFieldEnum,
    datasetTypeEnum,
  } from '/@/api/business/model/datasetModel';
  import { useModal } from '/@/components/Modal';
  import CreateDatasetModal from './components/CreateDatasetForm.vue';
  import ListCard from './components/DatasetListCard.vue';
  import { datasetListSortOption, SortTypeOption } from '../datasetContent/components/data';
  import { SortTypeEnum } from '/@/api/model/baseModel';
  import { ScrollContainer, ScrollActionType } from '/@/components/Container/index';
  import { handleScroll } from '/@/utils/business/scrollListener';
  import CollContainer from '/@@/CollContainer/index.vue';
  import DatePicker from '/@@/DatePicker/index.vue';
  import type { Dayjs } from 'dayjs';
  import datasetEmpty from '/@/assets/images/dataset/dataset_empty.png';
  import { setEndTime, setStartTime } from '/@/utils/business/timeFormater';
  import CustomRadio from '/@@/CustomRadio/index.vue';
  import { useLoading } from '/@/components/Loading';
  import Icon, { SvgIcon } from '/@/components/Icon';
  import { useFlowLayout } from '/@/hooks/web/useFlowLayout';
  const annotationStatus = ref<any>();
  const start = ref<Nullable<Dayjs>>(null);
  const type = ref<Nullable<string>>(null);
  const end = ref<Nullable<Dayjs>>(null);
  const scrollRef = ref<Nullable<ScrollActionType>>(null);
  const name = ref<string>('');
  const sortField = ref<SortFieldEnum>(SortFieldEnum.CREATED_AT);
  const sortType = ref<SortTypeEnum>(SortTypeEnum.ASC);
  const { t } = useI18n();
  const canload = ref(true);
  const { prefixCls } = useDesign('datasetList');
  const [registerCreateModal, { openModal: openCreateModal, closeModal: closeCreateModal }] =
    useModal();
  const total = ref<number>(0);
  const pageNo = ref<number>(1);
  const listPage = ref();

  const typeFilter = [
    { label: 'Lidar Fusion', value: datasetTypeEnum.LIDAR_FUSION },
    { label: 'Lidar Basic', value: datasetTypeEnum.LIDAR_BASIC },
    { label: 'Image', value: datasetTypeEnum.IMAGE },
    { label: 'Text', value: datasetTypeEnum.TEXT },
  ];
  const [openFullLoading, closeFullLoading] = useLoading({
    target: listPage,
  });
  let { cardHeight, cardWidth, paddingX } = useFlowLayout('basic-datasetList-list', 105);
  watchEffect(() => {
    cardHeight, cardWidth, paddingX;
  });
  let loading = false;
  const loadMore = () => {
    if (canload.value && !loading) {
      fetchList(filterForm, true);
    }
  };
  onMounted(() => {
    setTimeout(() => {
      fetchList(filterForm);
    }, 50);
    handleScroll(
      scrollRef,
      () => {
        loadMore();
      },
      canload.value,
    );
  });
  let filterForm = reactive({
    name,
    sortField,
    createStartTime: start,
    createEndTime: end,
    ascOrDesc: sortType,
    type,
    annotationStatus: annotationStatus,
  });
  // Answers to an older search are left out. They may arrive after the new ones.
  let asked = 0;
  let timeout;
  watch(filterForm, (count) => {
    /* ... */

    if (
      (count.createStartTime && !count.createEndTime) ||
      (!count.createStartTime && count.createEndTime)
    ) {
      return;
    }
    asked++;
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      handleReset();
      fetchList(count);
    }, 400);
  });
  const list = ref<DatasetListItem[]>([]);

  const fetchList = async (filter, fetchType?) => {
    const mine = fetchType ? asked : ++asked;
    // A page that fails is asked for again, so it counts only once it is here.
    const wanted = fetchType ? pageNo.value + 1 : pageNo.value;
    loading = true;
    openFullLoading();
    const params = {
      pageNo: wanted,
      pageSize: 16,
      ...filter,
      createStartTime:
        filter.createStartTime && filter.createEndTime
          ? setStartTime(filter.createStartTime)
          : undefined,
      createEndTime:
        filter.createEndTime && filter.createStartTime
          ? setEndTime(filter.createEndTime)
          : undefined,
    };
    try {
      if (fetchType) {
        const res: DatasetListGetResultModel = await datasetListApi(params);
        if (mine !== asked) return;
        pageNo.value = wanted;
        list.value = list.value.concat(res.list);
        if (res.list.length === 0) {
          canload.value = false;
        }
        total.value = res.total;
      } else {
        const res: DatasetListGetResultModel = await datasetListApi(params);
        if (mine !== asked) return;
        list.value = res.list;
        total.value = res.total;
      }
    } catch (e) {
      if (!fetchType && mine === asked) {
        list.value = [];
        total.value = 0;
      }
    }
    if (mine === asked) {
      loading = false;
      closeFullLoading();
    }
  };

  // onBeforeMount(async () => {
  // });

  const handleCreate = () => {
    openCreateModal();
  };

  const handleReset = async () => {
    unref(scrollRef)?.scrollTo(0);
    pageNo.value = 1;
    canload.value = true;
  };

  const resetFilter = () => {
    filterForm.name = '';
    filterForm.sortField = SortFieldEnum.CREATED_AT;
    filterForm.createStartTime = null;
    filterForm.createEndTime = null;
    filterForm.ascOrDesc = SortTypeEnum.ASC;
    filterForm.type = null;
    filterForm.annotationStatus = undefined;
  };

  provide('fetchList', () => {
    handleReset();
    fetchList(filterForm);
  });
</script>
<style lang="less" src="./catalog.less"></style>
<style lang="less" scoped>
  .wrapper {
    display: flex;
    gap: 16px;
    height: calc(100% - 52px);
    max-width: 1240px;
    margin: auto;
  }
  .@{namespace}-datasetList-list {
    flex: 1;
    min-width: 0;
    :deep(.dataset-list-card-scroll) {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(min(100%, v-bind(cardWidth)), 1fr));
      padding-bottom: 24px;
      .listcard {
        min-width: 0;
        padding: 8px;
        min-height: v-bind(cardHeight);
      }
    }
  }
  .sider {
    flex: 0 0 268px;
    max-height: 100%;
    align-self: flex-start;
    overflow: auto;
    padding: 16px;
    border: 1px solid #e2e2e7;
    border-radius: 12px;
    background: white;

    .custom-item, .filter > .flex {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 12px;
    }
    .font-bold { font-size: 17px; font-weight: 600; }
    .filter { border-top: 1px solid #e2e2e7; padding-top: 12px; }
    button {
      width: 32px;
      height: 32px;
      border: none;
      border-radius: 8px;
      background: #f5f5f7;
      cursor: pointer;
    }
    :deep(.ant-radio-group) { display: flex; flex-wrap: wrap; gap: 8px; }
    :deep(.ant-radio-wrapper) { font-size: 13px; margin: 0; }
    :deep(.header) {
      background: white;
      color: #1d1d1f;
      .title { font-size: 14px; font-weight: 600; color: inherit; }
      .wrapper > :first-child { color: #5c5c61 !important; }
    }
    :deep(.ant-picker) { width: 108px !important; padding: 4px 8px; }
    :deep(.options) {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      .item {
        margin: 0;
        padding: 6px 8px;
        background: #f5f5f7;
        border-radius: 8px;
        font-size: 13px;
        color: #1d1d1f;
        &.active { color: white; background: #087568; font-weight: 600; }
      }
    }
  }
</style>
