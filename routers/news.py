
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession


from config.db_conf import get_db
from crud import news, history
from models.users import User
from utils.auth import get_current_user

# 创建APIRouter 实例
# ["news"] 折叠 分组标签
router = APIRouter(prefix="/api/news",tags=["news"])

# 接口实现流程
# 1.定义模块化路由  --> API 接口规范文档
# 2.定义模型类 --> 数据库表（数据库设计文档）
# 3.在CRUD文件夹里面创建文件，封装操作数据库的方法
# 4.在路由处理函数里面调用crud封装好的方法，相应结果

@router.get("/categories")
async def get_categories(
        skip: int = 0,
        limit: int = 100,
        db: AsyncSession = Depends(get_db)
):
    # 先获取数据库里面的新闻分类依据 --> 先定义模型类 --> 封装查询数据的方法
    categories = await news.get_categories(db, skip, limit)
    return {
        "code": 200,
        "message": "获取新闻分类成功",
        "data": categories
    }

@router.get("/list")
async def get_news_list(
        category_id: int = Query(..., alias="categoryId"),
        page: int = 1,
        page_size: int = Query(10, alias="pageSize",le= 100),
        db: AsyncSession = Depends(get_db)
):
    """
        获取新闻列表
        :param category_id: 新闻分类 ID
        :param page: 当前页码
        :param page_size: 每页数据条数
        :param db: 数据库异步会话
        :return: 分页格式的新闻列表响应
        """
    offset = (page - 1) * page_size
    news_list = await news.get_news_list(db, category_id, offset, page_size)
    total = await news.get_news_count(db, category_id)

    #（跳过的 + 当前列表里面的数量）< 总量
    has_more = (offset + len(news_list)) < total


    # 思路： 处理分页规则 --> 查询新闻列表 --> 计算总量 --> 计算是否还有更多
    return {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more,
        }
    }



@router.get("/detail")
async def get_news_detail(news_id: int = Query(..., alias="id", description="新闻ID"),db: AsyncSession = Depends(get_db)):
    # 获取新闻详情 + 浏览量+1 + 相关新闻
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻不存在")

    views_res = await news.increase_news_views(db, news_detail.id)
    if not views_res:
        raise HTTPException(status_code=404, detail="新闻不存在")

    related_news = await news.get_related_news(db, news_detail.id, news_detail.category_id)
    return {
      "code": 200,
      "message": "success",
      "data": {
        "id": news_detail.id,
        "title": news_detail.title,
        "content": news_detail.content,
        "image": news_detail.image,
        "author": news_detail.author,
        "publishTime": news_detail.publish_time,
        "categoryId": news_detail.category_id,
        "views": news_detail.views,
        "relatedNews": related_news
      }
    }

