<template>
  <div>
    <div :class="`${prefixCls}`">
      <div class="lockedMask" v-if="lockedNum && lockedNum > 0">
        <div class="flex-1 flex">
          <Icon icon="ant-design:info-circle-outlined" color="#FCB17A" class="mt-1" />
          <span class="ml-2">
            You have {{ lockedNum }} item(s) locked by an older annotation. Unlock them to manage this data
          </span>
        </div>
        <div class="actions">
          <Button type="primary" @click="handleUnlock">Unlock</Button>
        </div>
      </div>
      <div :class="`${prefixCls}-content`">
        <AnnotateData
          :dataset="labelOf === undefined || !info ? undefined : { id: Number(id), type: info.type }"
          :data="labelOf"
          @close="labelOf = undefined"
        />
        <MergeModal @register="register" :selectedList="selectedList" @fetchList="fixedFetchList" />
        <FrameMultipleModal
          @register="frameRegister"
          :selectedList="selectedList"
          @fetchList="fixedFetchList"
        />
        <Tools
          v-if="info?.type"
          :cardMaxSliderWidth="maxSliderWidth"
          v-model:cardSliderWidthValue="sliderWidthValue"
          :cardResetWidth="resetWidth"
          :sliderValue="sliderValue"
          :setSlider="setSlider"
          :selectedList="selectedList"
          :dataList="list"
          :pageType="type"
          :datasetType="info?.type"
          @handleMakeFrame="handleMakeFrame"
          @handleSelectAll="handleSelectAll"
          @handleUnselectAll="handleUnselectAll"
          @handleUngroup="handleUngroup"
          @handleDelete="handleDelete"
          @handleMerge="openModal"
          @handleMultipleFrame="openFrameModal"
          @label="labelOf = parentIdScene"
          @fetchList="fixedFetchList"
          v-model:name="name"
        >
          <template #scene>
            <div key="scene" class="tool-info" v-if="type === PageTypeEnum.frame">
              <button type="button" class="back-btn" @click="handleBack">
                <Icon icon="ep:back" size="16" />
                <span class="text">{{ t('common.back') }}</span>
              </button>
              <div class="frame-name">{{ frameDetailName }}</div>
            </div>
          </template>
        </Tools>
        <div
          class="list"
          v-show="list.length > 0"
          :style="type === PageTypeEnum.frame ? 'height:calc(100vh - 230px)' as any : null"
        >
          <ScrollContainer ref="scrollRef" :loadMore="loadMore" :canload="canload">
            <!-- <div :key="i.id + Math.random()" v-for="i in list"> {{ i.name }}-{{ i.id }} </div> -->
            <!-- :key="i.id + Math.random()" -->
            <ImgCard
              class="listcard"
              v-for="i in list"
              :key="i.id"
              @handleSelected="handleSelected"
              @label="(data) => (labelOf = data)"
              :showAnnotation="false"
              :isSelected="selectedList.filter((item) => item === i.id).length > 0"
              :data="i"
              :info="info"
              :type="type"
              @handleDelete="handleDeleteSingle"
              @handleChangeType="handleChangeType"
            />
          </ScrollContainer>
        </div>
        <div v-if="list.length === 0" class="empty">
          <div class="text-center wrapper">
            <img class="inline-block mb-4" width="136" :src="datasetEmpty" alt="" />
            <div class="mb-4 text-primary">No items in this dataset yet.</div>
            <!-- <Button :size="ButtonSize.LG" gradient @click="handleUpload">Upload Data</Button> -->
          </div>
        </div>
      </div>
      <div class="sider" style="padding-top: 0">
        <div class="custom-item font-bold mb-2 flex justify-between">
          <div class="font-bold">Filter and Sort</div>

          <button type="button" class="icon-button" aria-label="Reset the filters" title="Reset the filters" @click="resetFilter">
            <SvgIcon name="reload" />
          </button>
        </div>
        <div>Sort with</div>
        <div class="custom-item">
          <Select aria-label="Sort with" style="flex: 1" size="small" v-model:value="sortField">
            <Select.Option v-for="item in dataSortOption" :key="item.value" :value="item.value">
              {{ item.label }}
            </Select.Option>
          </Select>
        </div>

        <div class="custom-item">
          <Radio.Group name="sortType" v-model:value="sortType">
            <Radio v-for="item in SortTypeOption" :key="item.value" :value="item.value">
              <span class="radioText">{{ item.label }}</span>
            </Radio>
          </Radio.Group>
        </div>
        <div class="filter">
          <div class="font-bold mb-2 flex justify-between">
            <div>Filter with data</div>
          </div>
          <CollContainer icon="mdi:calendar-month" title="Uploaded at">
            <DatePicker v-model:start="start" v-model:end="end" />
          </CollContainer>
        </div>
      </div>
    </div>
  </div>
</template>
<script lang="ts" setup>
  import {
    ref,
    // computed,
    unref,
    onBeforeMount,
    reactive,
    watch,
    onMounted,
    onUnmounted,
    watchEffect,
  } from 'vue';
  import { useDesign } from '/@/hooks/web/useDesign';
  import {
    datasetApi,
    deleteBatchDataset,
    getLockedByDataset,
    makeFrameSeriesApi,
    ungroupFrameSeriesApi,
    unLock,
  } from '/@/api/business/dataset';
  import { ScrollContainer, ScrollActionType } from '/@/components/Container/index';
  import { useRoute } from 'vue-router';
  import {
    DatasetGetResultModel,
    DatasetItem,
    DatasetListItem,
    SortFieldEnum,
  } from '/@/api/business/model/datasetModel';
  import { dataSortOption, SortTypeOption, PageTypeEnum } from './components/data';
  // import emitter from 'tiny-emitter/instance';
  import ImgCard from './components/ImgCard.vue';
  import Tools from './components/Tools.vue';
  import { Select, Radio, Modal } from 'ant-design-vue';
  import { useI18n } from '/@/hooks/web/useI18n';
  import { datasetItemDetail } from '/@/api/business/dataset';
  import { dataTypeEnum } from '/@/api/business/model/datasetModel';
  import CollContainer from '/@@/CollContainer/index.vue';
  import DatePicker from '/@@/DatePicker/index.vue';
  import type { Dayjs } from 'dayjs';
  import { SortTypeEnum } from '/@/api/model/baseModel';
  import { useModal } from '/@/components/Modal';
  import Icon, { SvgIcon } from '/@/components/Icon';
  import MergeModal from './components/MergeModal.vue';
  import FrameMultipleModal from './components/FrameMultipleModal.vue';
  import { handleScroll } from '/@/utils/business/scrollListener';
  import datasetEmpty from '/@/assets/images/dataset/data_empty.png';
  import AnnotateData from '/@/views/vam/AnnotateData.vue';
  import { setDatasetBreadcrumb } from '/@/utils/business';
  import { useLoading } from '/@/components/Loading';
  import { setEndTime, setStartTime } from '/@/utils/business/timeFormater';
  import { Button } from '/@/components/BasicCustom/Button';
  import { useFlowLayout } from '/@/hooks/web/useFlowLayout';
  // import { VScroll } from '/@/components/VirtualScroll/index';
  // const [warningRegister, { openModal: openWarningModal, closeModal: closeWarningModal }] =
  //   useModal();
  /** The clicked data, 0 for the whole dataset */
  const labelOf = ref<number>();
  const [open, close] = useLoading({});
  const { query } = useRoute();
  const { t } = useI18n();
  const { prefixCls } = useDesign('datasetContent');
  //TODO 暂时不确定数据类型，使用any占位
  const list = ref<DatasetItem[]>([]);
  const selectedList: any = ref([]);
  const sliderValue = ref<number>(4);
  const info = ref<DatasetListItem>();
  const start = ref<Nullable<Dayjs>>(null);
  const end = ref<Nullable<Dayjs>>(null);
  const name = ref<string>('');
  const sortField = ref<SortFieldEnum | undefined>(SortFieldEnum.NAME);
  const sortType = ref<SortTypeEnum>(SortTypeEnum.ASC);
  const lockedId = ref<number>(0);
  const lockedNum = ref<number>(0);
  const type = ref<PageTypeEnum>(PageTypeEnum.list);
  const { id, dataId } = query;
  const [register, { openModal }] = useModal();
  const [frameRegister, { openModal: openFrameModal }] = useModal();
  const scrollRef = ref<Nullable<ScrollActionType>>(null);
  const total = ref<number>(0);
  const pageNo = ref<number>(1);
  const canload = ref(true);
  onBeforeMount(async () => {
    // fetchList({});
    // max.value = await getMaxCountApi({ datasetId: id as unknown as number });
    // endCount.value = max.value;
    info.value = await datasetItemDetail({ id: id as string });
    setDatasetBreadcrumb(info.value.name, info.value.type);
  });

  let filterForm = reactive({
    name,
    createStartTime: start,
    sortField,
    ascOrDesc: sortType,
    createEndTime: end,
  });
  let timeout;

  const loadMore = () => {
    if (canload.value && !loading) {
      pageNo.value++;
      fetchList(filterForm, true);
    }
  };
  onMounted(async () => {
    getLockedData();
    fetchList(filterForm);
    document.addEventListener('visibilitychange', getLockedData);
    handleScroll(
      scrollRef,
      () => {
        loadMore();
      },
      canload.value,
    );
    watch(filterForm, () => {
      /* ... */
      clearTimeout(timeout);
      timeout = setTimeout(() => {
        fetchFilterFun(filterForm);
      }, 400);
    });
  });

  onUnmounted(async () => {
    canload.value = true;
    document.removeEventListener('visibilitychange', getLockedData);
    // window.sessionStorage.removeItem('breadcrumbTitle');
    // window.sessionStorage.removeItem('breadcrumbType');
  });

  const getLockedData = async () => {
    const res = await getLockedByDataset({
      datasetId: id,
    });
    if (res) {
      // openWarningModal();
      lockedId.value = res.recordId;
      lockedNum.value = res.lockedNum || 0;
      // fixedFetchList();
    } else {
      lockedNum.value = 0;
      // closeWarningModal();
      // fixedFetchList();
    }
  };

  const fetchFilterFun = async (filter) => {
    handleReset();
    fetchList(filter, false);
  };

  const resetFilter = () => {
    filterForm.name = '';
    filterForm.createStartTime = null;
    filterForm.sortField = SortFieldEnum.NAME;
    filterForm.ascOrDesc = SortTypeEnum.ASC;
    filterForm.createEndTime = null;
  };

  // Answers to an older search are left out. They may arrive after the new ones.
  let asked = 0;
  let loading = false;
  const fetchList = async (filter?, fetchType?) => {
    const ask = ++asked;
    loading = true;
    open();
    let params = {
      pageNo: pageNo.value,
      pageSize: 16,
      datasetId: id as string,
      // listType: listTypeEnum.list,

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
    if (dataId) {
      params.ids = [dataId].toString();
    }

    if (type.value == PageTypeEnum.frame) {
      params.parentId = parentIdScene.value;
    }

    try {
      const res: DatasetGetResultModel = await datasetApi(params);
      if (ask !== asked) return;
      if (fetchType) {
        list.value = list.value.concat(res.list);
        if (res.list.length === 0) {
          canload.value = false;
        }
        total.value = res.total;
      } else {
        list.value = res.list;
        total.value = res.total;
      }
    } catch (error) {
      console.log(error);
      // The same page is asked for again on the next scroll
      if (ask === asked && fetchType) pageNo.value--;
    } finally {
      if (ask === asked) {
        loading = false;
        close();
      }
    }
  };

  const fixedFetchList = () => {
    fetchFilterFun(filterForm);
  };

  const handleMakeFrame = async () => {
    await makeFrameSeriesApi({
      datasetId: id as unknown as number,
      dataIds: selectedList.value,
    });
    fixedFetchList();
  };

  const handleUngroup = async () => {
    await ungroupFrameSeriesApi({
      datasetId: id as unknown as number,
      dataIds: selectedList.value,
    });
    fixedFetchList();
  };

  const handleDelete = async () => {
    Modal.confirm({
      title: () => 'Delete Data',
      content: () =>
        'Are you sure to delete the selected items or series?This action is irreversible',
      okText: t('common.delText'),
      okButtonProps: {
        danger: true,
      },
      onOk() {
        return deleteBatchDataset({
          ids: selectedList.value,
          datasetId: id as unknown as number,
        })
          .catch(() => {})
          .then(fixedFetchList);
      },
      // eslint-disable-next-line @typescript-eslint/no-empty-function
      onCancel() {},
    });
  };

  const handleDeleteSingle = async (dataId, callback) => {
    try {
      await deleteBatchDataset({
        ids: [dataId],
        datasetId: id as unknown as number,
      });
    } catch (e) {}
    fixedFetchList();
    if (callback) callback();
  };

  const handleUnlock = async () => {
    await unLock({ id: lockedId.value });
    window.location.reload();
  };

  // const getWidth = computed(() => {
  //   return 100 / unref(sliderValue);
  // });

  const setSlider = (val) => {
    sliderValue.value = val;
  };

  // const handleUpload = () => {
  //   console.log(emitter);
  //   emitter.emit('handleUploadModal');
  // };

  const handleSelected = (flag: boolean, id: string) => {
    console.log(flag, id);
    const index = unref(selectedList).findIndex((item: string) => id === item);

    if (index === -1 && flag) {
      unref(selectedList).push(id);
    }

    if (index > -1 && !flag) {
      unref(selectedList).splice(index, 1);
    }
  };

  const handleSelectAll = () => {
    selectedList.value = list.value.filter((item) => !item.lockedBy).map((item) => item.id);
  };
  const handleUnselectAll = () => {
    selectedList.value = [];
  };

  // Open Frame
  const frameDetailName = ref<string>('');
  const parentIdScene = ref<number>(0);
  const handleChangeType = (value, id, name) => {
    // Frames
    if (value == dataTypeEnum.FRAME_SERIES) {
      parentIdScene.value = id;
      frameDetailName.value = name;
      type.value = PageTypeEnum.frame;
      fetchFilterFun(filterForm);
    }
  };
  const handleBack = () => {
    parentIdScene.value = 0;
    frameDetailName.value = '';
    type.value = PageTypeEnum.list;
    fetchFilterFun(filterForm);
  };

  const handleReset = async () => {
    // list.value = [];
    unref(scrollRef)?.scrollTo(0);
    pageNo.value = 1;
    selectedList.value = [];
    canload.value = true;
  };

  let sliderWidthValue = ref<number>(200);
  let { cardHeight, cardWidth, paddingX, changeWidth, resetWidth, maxSliderWidth } = useFlowLayout(
    'list',
    0,
  );

  watch(sliderWidthValue, (count) => {
    changeWidth(count);
  });
  watch(cardWidth, (count) => {
    sliderWidthValue.value = parseInt(count);
  });
  watchEffect(() => {
    // @ts-ignore
    cardHeight, paddingX;
  });
</script>
<style lang="less" scoped>
  @import url(./index.less);

  .list {
    margin: 0 -10px;
    position: relative;
    display: flex;
    height: calc(100vh - 226px) !important;

    :deep(.scrollbar__view) {
      width: 100%;
      display: grid;
      grid-template-columns: repeat(auto-fill, v-bind(cardWidth)) !important;
      gap: 0px !important;
      justify-content: center;
    }

    .listcard {
      margin: v-bind(paddingX) !important;
      height: v-bind(cardHeight) !important;
    }
  }
</style>
