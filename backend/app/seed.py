from datetime import datetime, timedelta

from .auth import hash_password
from .database import SessionLocal
from .models import (
    ChecklistItem,
    Expense,
    ItineraryItem,
    JoinRequest,
    Message,
    Photo,
    Poll,
    PollVote,
    Post,
    Report,
    Review,
    Team,
    TeamMember,
    User,
)
from .utils import dumps


def _profile(travel_types, interests, pace, budget):
    return dumps(
        {
            "travel_types": travel_types,
            "interests": interests,
            "pace": pace,
            "budget": budget,
        }
    )


def seed():
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return
        now = datetime.now()

        admin = User(
            student_no="admin",
            name="平台管理员",
            password_hash=hash_password("admin123"),
            status="approved",
            role="admin",
            profile_json=_profile([], [], "适中", "适中"),
            bio="负责学籍审核与社区秩序维护",
        )
        users = [
            admin,
            User(
                student_no="20230001",
                name="林小满",
                password_hash=hash_password("123456"),
                status="approved",
                profile_json=_profile(["徒步", "露营"], ["摄影", "美食", "徒步"], "悠闲", "适中"),
                bio="周末在四明山和西湖之间反复横跳，相机不离手。",
                created_at=now - timedelta(days=40),
            ),
            User(
                student_no="20230002",
                name="陈野",
                password_hash=hash_password("123456"),
                status="approved",
                profile_json=_profile(["徒步", "露营", "骑行"], ["徒步", "露营", "骑行"], "紧凑", "经济"),
                bio="背包里永远有一顶帐篷，说走就走。",
                created_at=now - timedelta(days=38),
            ),
            User(
                student_no="20230003",
                name="苏晴",
                password_hash=hash_password("123456"),
                status="approved",
                profile_json=_profile(["City Walk", "海岛"], ["美食", "音乐", "摄影"], "悠闲", "品质"),
                bio="城市漫步爱好者，寻找巷子里的咖啡香。",
                created_at=now - timedelta(days=30),
            ),
            User(
                student_no="20230004",
                name="周舟",
                password_hash=hash_password("123456"),
                status="approved",
                profile_json=_profile(["海岛", "潜水"], ["潜水", "海岛", "美食"], "适中", "适中"),
                bio="想去看更多海岛日出，正在攒潜水日志。",
                created_at=now - timedelta(days=25),
            ),
            User(
                student_no="20230005",
                name="许知远",
                password_hash=hash_password("123456"),
                status="pending",
                profile_json=_profile(["徒步"], ["摄影"], "适中", "经济"),
                bio="刚注册的新同学",
                created_at=now - timedelta(hours=3),
            ),
        ]
        db.add_all(users)
        db.flush()
        me, chen, su, zhou, _ = users[1], users[2], users[3], users[4], users[5]

        posts = [
            Post(
                author_id=me.id,
                type="team",
                title="四明山周末看云海，缺 2 位同频旅伴",
                content="计划周六早上从校门口出发，下午上山扎营，周日清晨看云海后下撤。全程慢节奏，以拍照和看风景为主，不赶路。希望队友能一起分摊装备和费用，有基础徒步经验更好。",
                destination="四明山",
                start_date="2026-11-07",
                days=2,
                budget=500,
                tags_json=dumps(["徒步", "摄影", "露营"]),
                circle="山野户外",
                max_members=4,
                status="closed",
                created_at=now - timedelta(days=6),
            ),
            Post(
                author_id=chen.id,
                type="team",
                title="寒假环海南岛骑行，找长期搭子",
                content="计划用 7 天从海口骑到三亚，日均 60-80 公里，住青旅为主。已有两人，想再找一位会修车的队友，费用全程 AA。",
                destination="海南",
                start_date="2027-01-18",
                days=7,
                budget=3000,
                tags_json=dumps(["骑行", "海岛", "美食"]),
                circle="山野户外",
                max_members=4,
                created_at=now - timedelta(days=2),
            ),
            Post(
                author_id=su.id,
                type="note",
                title="杭州 City Walk 私藏路线：从馒头山到南宋御街",
                content="一条适合周末下午慢慢走的路线：馒头山社区看老房子，凤凰山脚喝咖啡，再一路走到南宋御街。全程 6 公里左右，沿途有 3 家值得停下的小店。",
                destination="杭州",
                tags_json=dumps(["美食", "摄影"]),
                circle="城市漫游",
                created_at=now - timedelta(hours=5),
            ),
            Post(
                author_id=zhou.id,
                type="note",
                title="舟山两天一夜看海攻略（含人均预算）",
                content="周五晚出发，周六在东沙看日出，下午去大青山，晚上住朱家尖民宿。人均预算 450 元，适合想短暂逃离校园的周末。",
                destination="舟山",
                days=2,
                budget=450,
                tags_json=dumps(["海岛", "日出"]),
                circle="海岛度假",
                created_at=now - timedelta(hours=30),
            ),
            Post(
                author_id=me.id,
                type="chat",
                title="有没有人这周末想去龙井村喝茶？",
                content="最近天气很好，想找个下午去龙井村走走，顺便喝杯茶。有人一起吗？",
                destination="龙井村",
                tags_json=dumps(["美食", "摄影"]),
                circle="闲聊",
                created_at=now - timedelta(hours=3),
            ),
            Post(
                author_id=me.id,
                type="team",
                title="本周六环西湖骑行，慢速休闲局",
                content="顺时针环湖一圈，中途在苏堤和北山街拍照休息，全程不赶时间。新手也欢迎，共享单车即可。",
                destination="西湖",
                start_date="2026-10-24",
                days=1,
                budget=80,
                tags_json=dumps(["骑行", "摄影", "美食"]),
                circle="城市漫游",
                max_members=5,
                created_at=now - timedelta(hours=8),
            ),
        ]
        db.add_all(posts)
        db.flush()
        p1, p2, p3, p4, p5, p6 = posts

        teams = [
            Team(
                post_id=p1.id,
                name=p1.title,
                leader_id=me.id,
                destination=p1.destination,
                start_date=p1.start_date,
                days=p1.days,
                budget=p1.budget,
                status="finished",
                created_at=now - timedelta(days=6),
            ),
            Team(
                post_id=p2.id,
                name=p2.title,
                leader_id=chen.id,
                destination=p2.destination,
                start_date=p2.start_date,
                days=p2.days,
                budget=p2.budget,
                created_at=now - timedelta(days=2),
            ),
            Team(
                post_id=p6.id,
                name=p6.title,
                leader_id=me.id,
                destination=p6.destination,
                start_date=p6.start_date,
                days=p6.days,
                budget=p6.budget,
                created_at=now - timedelta(hours=8),
            ),
        ]
        db.add_all(teams)
        db.flush()
        t1, t2, t3 = teams
        db.add_all(
            [
                TeamMember(team_id=t1.id, user_id=me.id),
                TeamMember(team_id=t1.id, user_id=chen.id),
                TeamMember(team_id=t2.id, user_id=chen.id),
                TeamMember(team_id=t2.id, user_id=zhou.id),
                TeamMember(team_id=t3.id, user_id=me.id),
            ]
        )

        db.add_all(
            [
                JoinRequest(
                    post_id=p6.id,
                    applicant_id=su.id,
                    message="平时经常骑车，可以负责拍照和找吃的，希望加入！",
                    created_at=now - timedelta(hours=6),
                ),
                JoinRequest(
                    post_id=p6.id,
                    applicant_id=zhou.id,
                    message="刚好周六有空，体力没问题，可以帮忙带修车工具。",
                    created_at=now - timedelta(hours=4),
                ),
            ]
        )

        db.add_all(
            [
                Message(team_id=t1.id, user_id=me.id, content="装备清单我整理好了，大家看看还缺什么。", created_at=now - timedelta(days=5, hours=2)),
                Message(team_id=t1.id, user_id=chen.id, content="我带炉头和帐篷，你带相机就行。", created_at=now - timedelta(days=5, hours=1)),
                Message(team_id=t1.id, user_id=me.id, content="好，周六 8:30 校门口见。", created_at=now - timedelta(days=5)),
                Message(team_id=t2.id, user_id=chen.id, content="环岛计划初稿发在行程里了，看看节奏行不行。", created_at=now - timedelta(days=1, hours=5)),
                Message(team_id=t2.id, user_id=zhou.id, content="可以，我把潜水装备精简一下。", created_at=now - timedelta(days=1, hours=4)),
                Message(team_id=t3.id, user_id=me.id, content="周六天气不错，环湖走起，想来的同学直接申请。", created_at=now - timedelta(hours=7)),
            ]
        )

        db.add_all(
            [
                ItineraryItem(team_id=t1.id, day=1, time="08:30", title="校门口集合出发", note="地铁 + 大巴，约 2.5 小时", created_by=me.id),
                ItineraryItem(team_id=t1.id, day=1, time="12:00", title="山脚农家乐午餐", note="人均 40 元", created_by=chen.id),
                ItineraryItem(team_id=t1.id, day=1, time="15:00", title="徒步上山扎营", note="约 4 公里，爬升 300 米", created_by=me.id),
                ItineraryItem(team_id=t1.id, day=2, time="05:30", title="看日出云海", note="营地东侧观景台", created_by=me.id),
                ItineraryItem(team_id=t2.id, day=1, time="09:00", title="海口集合，取车出发", note="沿东线骑行", created_by=chen.id),
                ItineraryItem(team_id=t2.id, day=4, time="10:00", title="万宁休整半天", note="海边发呆 + 吃海鲜", created_by=zhou.id),
            ]
        )

        db.add_all(
            [
                Expense(team_id=t1.id, payer_id=me.id, amount=260, description="往返包车", participants_json=dumps([me.id, chen.id])),
                Expense(team_id=t1.id, payer_id=chen.id, amount=180, description="山脚晚餐", participants_json=dumps([me.id, chen.id])),
                Expense(team_id=t2.id, payer_id=chen.id, amount=600, description="租自行车押金", participants_json=dumps([chen.id, zhou.id])),
            ]
        )

        db.add_all(
            [
                ChecklistItem(team_id=t1.id, text="登山杖", done=True, created_by=me.id),
                ChecklistItem(team_id=t1.id, text="充电宝", done=True, created_by=me.id),
                ChecklistItem(team_id=t1.id, text="雨衣", done=False, created_by=chen.id),
                ChecklistItem(team_id=t1.id, text="相机备用电池", done=False, created_by=me.id),
                ChecklistItem(team_id=t3.id, text="共享单车月卡", done=True, created_by=me.id),
            ]
        )

        poll = Poll(
            team_id=t1.id,
            question="第一天午餐吃什么？",
            options_json=dumps(["山脚农家乐", "自带干粮", "镇上小馆"]),
            created_by=me.id,
        )
        db.add(poll)
        db.flush()
        db.add_all(
            [
                PollVote(poll_id=poll.id, user_id=me.id, option_index=0),
                PollVote(poll_id=poll.id, user_id=chen.id, option_index=2),
            ]
        )

        db.add_all(
            [
                Photo(
                    team_id=t1.id,
                    uploader_id=chen.id,
                    url="https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=sea%20of%20clouds%20at%20sunrise%20on%20a%20mountain%20ridge%2C%20camping%20tent%20in%20foreground%2C%20soft%20golden%20light%2C%20landscape%20photography&image_size=landscape_4_3",
                    caption="凌晨五点半的云海",
                    created_at=now - timedelta(days=3, hours=6),
                ),
                Photo(
                    team_id=t1.id,
                    uploader_id=me.id,
                    url="https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=mountain%20hiking%20trail%20through%20green%20forest%20in%20autumn%2C%20two%20hikers%20with%20backpacks%2C%20warm%20afternoon%20sunlight%2C%20candid%20travel%20photography&image_size=landscape_4_3",
                    caption="上山路上的秋色",
                    created_at=now - timedelta(days=3, hours=5),
                ),
            ]
        )

        db.add_all(
            [
                Review(
                    team_id=t1.id,
                    reviewer_id=chen.id,
                    target_id=me.id,
                    positive=True,
                    tags_json=dumps(["行程规划清晰", "拍照好看", "情绪稳定"]),
                    comment="节奏安排得很舒服，全程没有催促，下次还一起。",
                    created_at=now - timedelta(days=3),
                ),
            ]
        )

        db.add_all(
            [
                Report(
                    reporter_id=su.id,
                    target_type="user",
                    target_id=chen.id,
                    reason="申请组队时沟通态度不太友好，希望管理员核实。",
                    created_at=now - timedelta(hours=10),
                ),
                Report(
                    reporter_id=zhou.id,
                    target_type="post",
                    target_id=p3.id,
                    reason="该游记包含疑似商家推广内容，请核实。",
                    created_at=now - timedelta(hours=2),
                ),
            ]
        )

        db.commit()
    finally:
        db.close()
